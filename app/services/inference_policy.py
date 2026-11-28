"""Module egress restrictions (D-081), propagated across async task boundaries.

A stream installs scope for each resume, never across a yield to its consumer.
Nested calls can strengthen a restriction but cannot clear an enclosing one.
Unscoped document/intake paths are local-only because their contents cannot be
safely classified before transmitting them.
"""

from __future__ import annotations

import inspect
from collections.abc import AsyncGenerator, Callable, Iterator
from contextlib import aclosing, contextmanager
from contextvars import ContextVar
from functools import wraps
from ipaddress import ip_address
from typing import Any, ParamSpec, TypeVar, cast
from urllib.parse import urlparse

from app.services.prompts import ModuleSelectionRequired

UNSCOPED_REQUIRED_TEXT = (
    "Für Dokumente und Gesprächsverläufe ohne verlässlich gespeicherten Modulbezug "
    "ist nur lokale KI-Verarbeitung erlaubt. Ohne geeignetes aktiviertes lokales "
    "Profil bleibt die Vorbereitung deterministisch. Für eine Analyse mit "
    "ausdrücklicher Modulauswahl können Sie eine neue Analyse starten."
)
POLICY_REQUIRED_TEXT = (
    "Bitte wenden Sie sich zuerst an eine Strafverteidigung oder Opferberatung. "
    "Für diesen Bereich ist nur lokale KI-Verarbeitung erlaubt. Ohne aktiviertes "
    "lokales Analyse- und Embeddingprofil bleibt die Vorbereitung deterministisch; "
    "es werden keine Falldaten an externe KI-Dienste gesendet."
)
_LOCAL_ONLY: ContextVar[bool] = ContextVar("citizen_local_inference_only", default=False)
P = ParamSpec("P")
R = TypeVar("R")


class InferencePolicyRequired(ModuleSelectionRequired):
    """The selected scope cannot use the configured inference destinations."""


def requires_local(legal_areas: list[str] | None) -> bool:
    from app.modules.runtime import get_manifest, request_modules

    return _LOCAL_ONLY.get() or any(
        get_manifest(mid).raw.get("inference_policy") == "local-only"
        for mid in request_modules(legal_areas)
    )


def _loopback_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password:
        return False
    host = parsed.hostname or ""
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def _local_configuration() -> bool:
    from app.core.config import settings
    from app.services.inference_profiles import get_active_profile

    try:
        profile = get_active_profile()
    except ValueError:
        return False
    return (
        profile.enabled
        and profile.data_residency == "on-prem"
        and _loopback_url(profile.chat_endpoint or "")
        and _loopback_url(settings.EMBEDDING_BASE_URL)
    )


def require_local_inference(legal_areas: list[str] | None) -> None:
    """Reject before retrieval/client creation, including mixed-module scope."""
    if requires_local(legal_areas) and not _local_configuration():
        from app.modules.runtime import get_manifest, request_modules

        restricted_module = any(
            get_manifest(mid).raw.get("inference_policy") == "local-only"
            for mid in request_modules(legal_areas)
        )
        raise InferencePolicyRequired(
            POLICY_REQUIRED_TEXT if restricted_module else UNSCOPED_REQUIRED_TEXT
        )


def enforce_outbound_policy(url: str) -> None:
    """Recheck the actual destination on every retry, stream and embedding call."""
    if _LOCAL_ONLY.get() and (not _local_configuration() or not _loopback_url(url)):
        from app.core.router import EgressBlockedError

        raise EgressBlockedError("Local inference required by module scope", "module_policy")


@contextmanager
def inference_scope(legal_areas: list[str] | None, *, unscoped: bool = False) -> Iterator[None]:
    token = _LOCAL_ONLY.set(unscoped or requires_local(legal_areas))
    try:
        yield
    finally:
        _LOCAL_ONLY.reset(token)


async def scoped_stream(
    stream: AsyncGenerator[str, None], legal_areas: list[str] | None, *, unscoped: bool = False
) -> AsyncGenerator[str, None]:
    try:
        while True:
            try:
                with inference_scope(legal_areas, unscoped=unscoped):
                    item = await anext(stream)
            except StopAsyncIteration:
                return
            yield item
    finally:
        with inference_scope(legal_areas, unscoped=unscoped):
            await stream.aclose()


def inference_bound(
    scope_arg: str | None = None, *, state: bool = False, unscoped: bool = False
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Bind a service boundary without leaking context to SSE consumers.

    ``state`` reads scope from a PipelineState or persisted state dictionary.
    ``unscoped`` is reserved for paths whose API has no trustworthy module scope.
    """

    def decorate(func: Callable[P, R]) -> Callable[P, R]:
        signature = inspect.signature(func)

        def areas(args: tuple[Any, ...], kwargs: dict[str, Any]) -> list[str] | None:
            bound = signature.bind(*args, **kwargs)
            value = bound.arguments.get(scope_arg) if scope_arg else None
            if state:
                value = (
                    value.get("legal_areas")
                    if isinstance(value, dict)
                    else getattr(value, "legal_areas", None)
                )
            return cast(list[str] | None, value)

        if inspect.isasyncgenfunction(func):

            @wraps(func)
            async def stream_wrapper(
                *args: P.args, **kwargs: P.kwargs
            ) -> AsyncGenerator[str, None]:
                scope = areas(args, kwargs)
                stream = cast(AsyncGenerator[str, None], func(*args, **kwargs))
                async with aclosing(scoped_stream(stream, scope, unscoped=unscoped)) as bounded:
                    async for item in bounded:
                        yield item

            return cast(Callable[P, R], stream_wrapper)

        @wraps(func)
        async def call_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            with inference_scope(areas(args, kwargs), unscoped=unscoped):
                return await func(*args, **kwargs)  # type: ignore[misc]

        return cast(Callable[P, R], call_wrapper)

    return decorate
