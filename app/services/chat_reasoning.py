"""Chat reasoning service — iterative conversation with the reasoning engine.

For the **first message** in a conversation that has documents, this triggers the
full 7-stage pipeline and captures the structured output as the assistant's response.

For **subsequent messages**, it performs focused RAG retrieval against the legal
corpus using the conversation context, then generates a grounded response that
references any uploaded documents and retrieved legal sources.
"""

# Semantic Version: 1.3.0 | 2026-11-16 — prompt set 3.0.0: P-11 rendered from the
# request's module profile (CR-05, F-05); optional legal_areas reach the
# first-message pipeline and the provenance marker; the appended citation
# instruction is folded into P-11; cut documents are marked (CR-07).
# 1.2.0 | 2026-11-16 — WP-96: the first-message pipeline
# terminal event embeds disclosure + provenance too (C-4 closed, D-059).
# 1.1.0 | 2026-08-25 — Art. 50(1)/(2) EU AI Act (D-032):
# the chat "done" event embeds disclosure + provenance alongside full_response.

from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator
from typing import Any

from app.core.config import settings
from app.core.pipeline import PipelineState, run_pipeline
from app.core.router import get_shared_client
from app.services.disclosure import build_disclosure_and_provenance
from app.services.inference_policy import inference_bound
from app.services.prompts import (
    ModuleSelectionRequired,
    get_chat_prompt,
    require_inference_scope,
    stage_max_tokens,
    stage_temperature,
)
from app.services.retrieval import retrieve_chunks_for_areas
from app.utils.tokens import trim_document, trim_text

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Chat system prompt
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


@inference_bound("legal_areas", unscoped=True)
async def run_first_message_pipeline(
    document_texts: list[str],
    legal_areas: list[str] | None = None,
) -> AsyncGenerator[str, None]:
    """Execute the full 7-stage pipeline on combined document texts.

    Yields SSE-formatted events, then a final event with section keys
    and the full ``final_output`` dict.

    Parameters
    ----------
    document_texts :
        Normalized texts of all documents attached to the conversation.
        They are joined with double newlines.
    legal_areas :
        Optional area keys (already validated by the route); empty or
        ``None`` permits deterministic preparation only.
    """
    combined_text = "\n\n".join(document_texts)
    state = PipelineState(input_text=combined_text, legal_areas=list(legal_areas or []))

    async for sse_event in run_pipeline(state):
        yield sse_event

    # Yield a compact final event matching the existing analyze endpoint format.
    # Art. 50(1)/(2) (WP-96, closes the D-032 coverage gap C-4): this terminal
    # event carries AI-generated text, so it gets the disclosure + provenance
    # like the analyze terminal event. Without legal_areas the pipeline (and
    # the marker) name no legal module.
    disclosure_info, provenance_marker = build_disclosure_and_provenance(settings, legal_areas)
    final_payload = {
        "sections": list(state.final_output.keys()),
        "final_output": state.final_output,
        "disclosure": disclosure_info.model_dump(mode="json"),
        "provenance": provenance_marker.model_dump(mode="json"),
    }
    yield f"data: {json.dumps(final_payload, ensure_ascii=False)}\n\n"


@inference_bound("legal_areas", unscoped=True)
async def generate_chat_response(
    messages: list[dict[str, str]],
    *,
    document_texts: list[str] | None = None,
    conversation_id: str | None = None,
    legal_areas: list[str] | None = None,
) -> AsyncGenerator[str, None]:
    """Generate a grounded chat response using RAG retrieval and conversation context.

    *legal_areas* (optional, validated by the route) selects the module
    profile P-11 is rendered with and the modules the provenance names.

    For each user message, this:
    1. Builds a search query from the message + document context.
    2. Retrieves relevant legal chunks from pgvector.
    3. Constructs a prompt with conversation history, documents, and chunks.
    4. Calls the LLM and streams the response character by character (SSE tokens).

    Parameters
    ----------
    messages :
        The full conversation history as OpenAI-style ``{role, content}`` dicts.
        The last message must be from the user.
    document_texts :
        Normalized texts of all attached documents (optional).
    conversation_id :
        Optional identifier for logging.
    """
    try:
        require_inference_scope(legal_areas)
    except ModuleSelectionRequired as exc:
        disclosure, provenance = build_disclosure_and_provenance(settings, legal_areas)
        payload = {
            "type": "done",
            "conversation_id": conversation_id,
            "full_response": str(exc),
            "selection_required": True,
            "disclosure": disclosure.model_dump(mode="json"),
            "provenance": provenance.model_dump(mode="json"),
        }
        yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        return

    client = get_shared_client()
    last_message = messages[-1]["content"] if messages else ""

    # ── Build retrieval query ──────────────────────────────────────────
    search_query = last_message
    if document_texts:
        doc_snippet = "\n".join(trim_text(t, 800) for t in document_texts[:3])
        search_query = f"Nutzerfrage: {last_message}\n\nDokumentauszug:\n{doc_snippet}"

    # ── Retrieve relevant legal chunks ─────────────────────────────────
    try:
        _, chunks = await retrieve_chunks_for_areas(
            legal_areas=list(legal_areas or []),
            issues=[],
            questions=[search_query],
            normalized_text=document_texts[0][:1200] if document_texts else last_message[:1200],
            client=client,
        )
    except Exception:
        logger.exception("Chat retrieval failed for conversation %s", conversation_id)
        chunks = []

    # ── Build the LLM prompt ───────────────────────────────────────────
    llm_messages: list[dict[str, str]] = []

    # System prompt with legal context
    system_parts = [get_chat_prompt("chat", legal_areas)]

    if document_texts:
        doc_context = _build_document_context(document_texts)
        system_parts.append(f"\n\nDem Nutzer liegen folgende Dokumente vor:\n{doc_context}")

    if chunks:
        chunk_context = _build_chunk_context(chunks)
        system_parts.append(f"\n\nRelevante Rechtsquellen aus dem lokalen Corpus:\n{chunk_context}")
        # The v2 citation instruction appended here ("Zitiere Paragraphen mit
        # exaktem Wortlaut") contradicted "kurz"; P-11 3.0.0 carries the rule.

    llm_messages.append({"role": "system", "content": "\n".join(system_parts)})

    # Conversation history (trimmed to budget)
    history = _trim_history(messages, max_chars=settings.MAX_FINAL_INPUT_CHARS)
    llm_messages.extend(history)

    # ── Call LLM and stream ────────────────────────────────────────────
    try:
        response_text = await client.chat_completion(
            llm_messages,
            temperature=stage_temperature("chat"),
            max_tokens=stage_max_tokens("chat"),
            model=settings.FINAL_MODEL,
            timeout=settings.FINAL_TIMEOUT_SEC,
            max_retries=1,
        )
    except Exception as exc:
        logger.exception("Chat LLM call failed for conversation %s", conversation_id)
        error_payload = {
            "error": "chat_llm_failed",
            "detail": str(exc),
        }
        yield f"data: {json.dumps(error_payload, ensure_ascii=False)}\n\n"
        return

    # Stream the response as SSE token events, followed by a final event.
    for i, chunk in enumerate(_tokenize_stream(response_text)):
        token_payload = {
            "type": "token",
            "index": i,
            "content": chunk,
        }
        yield f"data: {json.dumps(token_payload, ensure_ascii=False)}\n\n"

    # Final event signalling completion. Art. 50(1)/(2) EU AI Act (D-032):
    # the done event carries the disclosure the client must display plus the
    # machine-readable provenance marker, mirroring the analyze terminal event.
    disclosure_info, provenance_marker = build_disclosure_and_provenance(settings, legal_areas)
    done_payload = {
        "type": "done",
        "conversation_id": conversation_id,
        "full_response": response_text,
        "disclosure": disclosure_info.model_dump(mode="json"),
        "provenance": provenance_marker.model_dump(mode="json"),
    }
    yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------------------
# (Shared LLM client is in app.core.router via get_shared_client())
# Private helpers
# ---------------------------------------------------------------------------


def _build_document_context(document_texts: list[str]) -> str:
    """Build a concise document context for the system prompt."""
    parts: list[str] = []
    total_chars = 0
    max_doc_chars = settings.MAX_CHUNK_CONTEXT_CHARS // 2

    for i, text in enumerate(document_texts, 1):
        trimmed = trim_document(text, min(max_doc_chars, 3000))
        parts.append(f"Dokument {i}:\n{trimmed}")
        total_chars += len(trimmed)
        if total_chars >= max_doc_chars:
            break

    return "\n\n---\n\n".join(parts)


def _build_chunk_context(chunks: list[dict[str, Any]]) -> str:
    """Build a context string from retrieved legal chunks."""
    parts: list[str] = []
    max_chunks = min(len(chunks), settings.MAX_CHUNKS_FOR_FINAL)
    total_chars = 0

    for i, chunk in enumerate(chunks[:max_chunks]):
        hierarchy = chunk.get("hierarchy_path", chunk.get("hierarchy", "?"))
        text = chunk.get("text_content", chunk.get("text", ""))
        trimmed = trim_text(text, settings.MAX_CHUNK_CONTEXT_CHARS // max_chunks)
        parts.append(f"[Chunk {i + 1}] {hierarchy}\n{trimmed}")
        total_chars += len(trimmed)
        if total_chars >= settings.MAX_CHUNK_CONTEXT_CHARS:
            break

    return "\n\n---\n\n".join(parts)


def _trim_history(
    messages: list[dict[str, str]],
    *,
    max_chars: int = 5000,
) -> list[dict[str, str]]:
    """Trim conversation history so total characters fit within *max_chars*.

    Keeps the most recent messages (newest first trimming strategy), but
    always preserves the latest user message.
    """
    if not messages:
        return []

    # Always keep the last message (current user query).
    last = messages[-1]
    remaining = messages[:-1]

    result: list[dict[str, str]] = []
    total = len(last["content"])

    for msg in reversed(remaining):
        msg_chars = len(msg["content"])
        if total + msg_chars > max_chars:
            # Trim the oldest remaining message to fit budget.
            available = max_chars - total
            if available > 100:
                result.append(
                    {
                        "role": msg["role"],
                        "content": trim_text(msg["content"], available),
                    }
                )
            break
        result.append(msg)
        total += msg_chars

    result.reverse()
    result.append(last)
    return result


def _tokenize_stream(text: str, *, chunk_size: int = 80) -> list[str]:
    """Split *text* into roughly *chunk_size* character segments for SSE streaming.

    Splits on word boundaries (spaces) where possible to avoid breaking mid-word.
    """
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            # Try to break at a space.
            space = text.rfind(" ", start, end)
            if space > start + chunk_size // 2:
                end = space + 1
        chunks.append(text[start:end])
        start = end
    return chunks
