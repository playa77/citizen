"""D-081 policy contracts: real router, no live inference or network."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from unittest.mock import patch

import httpx
import pytest

from app.core.config import _get_settings
from app.core.router import EgressBlockedError, OpenRouterClient
from app.services.inference_profiles import InferenceProfile


def profile(**changes):
    return replace(
        InferenceProfile(
            name="local",
            label="local",
            data_residency="on-prem",
            avv_status="signed",
            pseudonymization="optional",
            host_allowlist=["127.0.0.1", "openrouter.ai"],
            chat_endpoint="http://127.0.0.1:11434/v1/chat/completions",
        ),
        **changes,
    )


@pytest.fixture
def policy_env(monkeypatch):
    # Raw manifest data keeps the policy tests independent of concurrent module assembly.
    from app.modules.runtime import get_manifest

    straf = replace(get_manifest("strafrecht"), raw={"inference_policy": "local-only"})
    original = get_manifest
    monkeypatch.setattr(
        "app.modules.runtime.get_manifest",
        lambda mid: straf if mid == "strafrecht" else original(mid),
    )
    monkeypatch.setattr(
        _get_settings(), "EMBEDDING_BASE_URL", "http://127.0.0.1:11434/v1/embeddings"
    )
    with patch("app.services.inference_profiles.get_active_profile", return_value=profile()):
        yield


@pytest.mark.parametrize(
    "scope", [["strafrecht"], ["sozialrecht", "strafrecht"], ["strafrecht", "sozialrecht"]]
)
async def test_restricted_scope_blocks_remote_chat_and_fallbacks(policy_env, scope):
    from app.services.inference_policy import inference_scope

    attempted = []

    async def send(request):
        attempted.append(str(request.url))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(chat_endpoint=None),
    ):
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as http:
            router = OpenRouterClient(client=http)
            with inference_scope(scope), pytest.raises(EgressBlockedError):
                await router.chat_completion(
                    [{"role": "user", "content": "synthetic"}],
                    models=["first", "fallback"],
                    max_retries=2,
                )
    assert attempted == []


async def test_local_chat_allowed_remote_embedding_blocked(policy_env, monkeypatch):
    from app.services.inference_policy import inference_scope

    attempted = []

    async def send(request):
        attempted.append(str(request.url))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as http:
        router = OpenRouterClient(client=http)
        with inference_scope(["strafrecht"]):
            assert await router.chat_completion([], model="local", max_retries=1) == "ok"
            monkeypatch.setattr(
                _get_settings(), "EMBEDDING_BASE_URL", "https://openrouter.ai/api/v1/embeddings"
            )
            with pytest.raises(EgressBlockedError):
                await router.get_embedding("synthetic")
            with pytest.raises(EgressBlockedError):
                await router.get_embeddings_batch(["synthetic"])
    assert attempted == ["http://127.0.0.1:11434/v1/chat/completions"]


async def test_nested_scope_and_child_task_cannot_weaken_restriction(policy_env):
    from app.services.inference_policy import enforce_outbound_policy, inference_scope

    with inference_scope(["strafrecht"]), inference_scope(["sozialrecht"]):

        async def child():
            with pytest.raises(EgressBlockedError):
                enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")

        await asyncio.create_task(child())
    # Restriction must not leak into the next request/task.
    enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")


@pytest.mark.parametrize(
    "override",
    [
        {"data_residency": "any"},
        {"enabled": False},
        {"chat_endpoint": "https://openrouter.ai/api/v1/chat/completions"},
    ],
)
def test_preflight_requires_enabled_local_profile(policy_env, override):
    from app.services.inference_policy import InferencePolicyRequired, require_local_inference

    with (
        patch(
            "app.services.inference_profiles.get_active_profile", return_value=profile(**override)
        ),
        pytest.raises(InferencePolicyRequired),
    ):
        require_local_inference(["strafrecht"])


def test_unscoped_documents_require_local_egress(policy_env):
    from app.services.inference_policy import enforce_outbound_policy, inference_scope

    with inference_scope(None, unscoped=True), pytest.raises(EgressBlockedError):
        enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")


async def test_stream_scope_is_reset_between_yields(policy_env):
    from app.services.inference_policy import enforce_outbound_policy, scoped_stream

    async def source():
        with pytest.raises(EgressBlockedError):
            enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")
        yield "one"
        with pytest.raises(EgressBlockedError):
            enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")
        yield "two"

    stream = scoped_stream(source(), ["strafrecht"])
    assert await anext(stream) == "one"
    enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")
    assert await anext(stream) == "two"
    await stream.aclose()


@pytest.mark.parametrize("scope", [["strafrecht"], ["strafrecht", "sozialrecht"]])
async def test_pipeline_prepares_without_retrieval_or_inference(policy_env, scope, monkeypatch):
    from app.core.pipeline import PipelineState, run_pipeline

    monkeypatch.setattr(_get_settings(), "OCR_QUALITY_ENABLED", False)
    monkeypatch.setattr(_get_settings(), "PSEUDONYMIZATION_ENABLED", False)
    state = PipelineState(input_text="Synthetischer Strafbefehl", legal_areas=scope)
    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(data_residency="any"),
    ):
        events = [event async for event in run_pipeline(state)]
    assert "Strafverteidigung" in state.final_output["ergebnis"]
    assert any("INFERENCE_POLICY_REQUIRED" in str(event) for event in events)
    assert not state.retrieved_chunks


@pytest.mark.parametrize("entry", ["conversation", "case", "reevaluate"])
async def test_chat_boundaries_refuse_before_any_client(policy_env, monkeypatch, entry):
    from app.services.case_chat import generate_case_chat_response, run_targeted_reevaluate
    from app.services.chat_reasoning import generate_chat_response

    async def forbidden(*args, **kwargs):
        raise AssertionError("case-derived network operation reached")

    monkeypatch.setattr("app.services.chat_reasoning.retrieve_chunks_for_areas", forbidden)
    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(data_residency="any"),
    ):
        if entry == "conversation":
            stream = generate_chat_response([], legal_areas=["strafrecht"])
        elif entry == "case":
            stream = generate_case_chat_response([], pipeline_output={}, legal_areas=["strafrecht"])
        else:
            stream = run_targeted_reevaluate(
                "classification",
                "",
                pipeline_state={
                    "input_text": "synthetic",
                    "legal_areas": ["strafrecht"],
                },
            )
        result = "".join([event async for event in stream])
    assert "Strafverteidigung" in result


async def test_unscoped_intake_uses_no_client(policy_env):
    from app.services.intake import IntakeError, _call_llm

    with (
        patch(
            "app.services.inference_profiles.get_active_profile",
            return_value=profile(data_residency="any"),
        ),
        pytest.raises(IntakeError, match="lokale"),
    ):
        await _call_llm([{"role": "user", "content": "synthetic"}])


async def test_unscoped_ocr_disables_ai_synthesis(policy_env, monkeypatch):
    from io import BytesIO

    from fastapi import UploadFile
    from starlette.datastructures import Headers

    from app.services.ocr import process_document

    modes = []

    async def extract(raw, cfg, *, synthesize):
        modes.append(synthesize)
        return "synthetic text"

    monkeypatch.setattr("app.services.ocr._process_image", extract)
    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(data_residency="any"),
    ):
        result = await process_document(
            UploadFile(
                file=BytesIO(b"synthetic"),
                filename="test.png",
                headers=Headers({"content-type": "image/png"}),
            ),
            synthesize=True,
        )
    assert result == "synthetic text"
    assert modes == [False]


async def test_restricted_stream_never_contacts_remote(policy_env):
    from app.services.inference_policy import inference_scope

    attempted = []

    async def send(request):
        attempted.append(str(request.url))
        return httpx.Response(500)

    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(chat_endpoint=None),
    ):
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as http:
            with inference_scope(["strafrecht"]):
                router = OpenRouterClient(client=http)
                with pytest.raises(EgressBlockedError):
                    async for _ in router.chat_completion_stream([], max_retries=1):
                        pass
    assert attempted == []


async def test_changing_conversation_module_cannot_export_retained_history(policy_env):
    from app.services.chat_reasoning import generate_chat_response

    # Conversation rows do not retain authoritative scope. Even a later peer
    # selection cannot make the retained offence history safe for external AI.
    with patch(
        "app.services.inference_profiles.get_active_profile",
        return_value=profile(data_residency="any"),
    ):
        events = [
            json.loads(e[6:])
            async for e in generate_chat_response(
                [
                    {"role": "user", "content": "synthetic criminal history"},
                    {"role": "assistant", "content": "synthetic previous answer"},
                    {"role": "user", "content": "next synthetic question"},
                ],
                legal_areas=["sozialrecht"],
            )
        ]
    assert events[-1]["selection_required"] is True
    assert "Gesprächsverläufe" in events[-1]["full_response"]


async def test_bound_stream_closes_source_before_returning_to_consumer(policy_env):
    from app.services.inference_policy import enforce_outbound_policy, inference_bound

    closed = []

    @inference_bound("legal_areas")
    async def source(legal_areas):
        try:
            yield "one"
        finally:
            with pytest.raises(EgressBlockedError):
                enforce_outbound_policy("https://openrouter.ai/api/v1/chat/completions")
            closed.append(True)

    stream = source(["strafrecht"])
    assert await anext(stream) == "one"
    await stream.aclose()
    assert closed == [True]
