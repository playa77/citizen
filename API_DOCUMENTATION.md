# Citizen API Documentation

**Current status (2026-11-28, D-082):** Owner-evaluated, approved and supported within the documented scope. Legal-area modules use tier `verified`; `andere` remains an approved routing-only catch-all at tier `experimental`. Earlier implementation snapshots below describe pre-approval status. This approval does not assert deployment ingestion, live-inference measurements, GUI acceptance or a processing lawful basis.


Complete reference for the Citizen HTTP API. A developer — human or agentic —
with no prior knowledge of this repository can build a fully functional client
against this document alone.

- **Product:** Citizen — local-first, evidence-constrained legal reasoning
  engine; core plus peer legal-area modules with no default module.
  German social law (SGB II / SGB X) is one module among the others.
  Citizen-side self-help and appointment preparation in
  the person's own legal matters only (D-035, DISCLAIMER 3.0.0).
- **Architecture:** single FastAPI service, PostgreSQL 16 + pgvector,
  OpenRouter LLM/embedding backends.
- **Interface:** this REST-ish JSON API is the **only** external network
  interface. There is no web UI, no GUI client in this repository. Since
  core 3.3.0 an optional, read-only MCP server (`python -m app.mcp`, stdio,
  roadmap WP-116, D-066) exposes a subset of the reference data — module
  catalog, deadline catalog, corpus status, statute text, citation check —
  to local MCP clients; it opens no port and is not part of this contract.

---

## 0. First blocking implementation TODO: selection and session restore

Complete [TODO.md](TODO.md), step 1, **before implementing any further
legal-area modules**. [D-069](docs/decisions/D-069-module-selection-and-session-restore.md)
requires GUI/desktop startup to present all modules for explicit loading
selection, with none preselected. When a saved session exists, also offer
**Restore last session**; do not restore automatically. Starting a new session
returns to module selection. Deployment enablement and maturity describe
availability, not session selection.

Clients must carry the chosen/restored scope explicitly through analysis,
chat, corpus setup and provenance. Catalog order must not imply preference.
Saved modules that are unavailable must be surfaced, not replaced with a
fallback. Session persistence and restoration are pending implementation;
this reference introduces no new session-restoration endpoint.

**Backend contract (D-070):** catalog responses contain neither `default_module`
nor `is_default`, including module detail and the equivalent MCP tools. Their
removal is the owner's explicit exception to D-039's additive `/api/v1` rule;
clients must remove reads of these fields. No deprecated or neutral copies remain.
Omitted/empty scope selects no legal module. Legal analysis/chat with no usable
module profile performs deterministic preparation only and requests a selection;
it neither borrows another module's prompts nor retrieves legal corpus data.
GUI selection and local session persistence remain the GUI owner's work.
See [D-070](docs/decisions/D-070-explicit-backend-module-scope.md) for the impact
assessment, approved policies and remaining verification boundaries.

## 1. Base URLs and deployment

| Environment | Base URL | Notes |
|---|---|---|
| Local dev (uvicorn) | `http://127.0.0.1:8000` | `uvicorn app.main:app --host 0.0.0.0 --port 8000` |
| Docker Compose | `http://localhost:8000` | service `citizen-app`; Postgres on `127.0.0.1:5432` |
| Production | behind nginx reverse proxy | proxy timeouts: 300–540 s for SSE endpoints |

All application endpoints are mounted under the `/api/v1` prefix. Two
service-level routes live outside it: `GET /health` and `GET /robots.txt`.

Machine-readable OpenAPI description is served by the app itself:

- `GET /openapi.json`
- `GET /docs` (Swagger UI), `GET /redoc`

## 2. Versioning

- **API version:** path-based (`/api/v1/...`). Breaking changes introduce a new
  prefix (`/api/v2`); v1 remains served during any transition.
- **Application version:** `GET /api/v1/meta/version` →
  `{"api_version": "3.4.0", "disclaimer_version": "v3.0.0", "disclosure_version": "1.0",
  "modules": {"sozialrecht": "1.5.0", …}}`. The package
  version is also embedded in the OpenAPI title and `/health`.
- **Module versions:** each legal-area module is versioned on its own (semver
  in its manifest); `GET /api/v1/modules` and the `modules` key of
  `meta/version` report them. Within `/api/v1` all changes are additive
  (D-039): new keys may appear in responses, existing keys keep their shape.
  **Authorized exception (D-070):** `default_module` and `is_default` are removed
  from the v1 module catalog list/detail responses, without a v2 transition.
- **Disclaimer version:** independent of the app version. Clients must fetch it
  via `GET /api/v1/meta/disclaimer/version` and echo it in `X-Disclaimer-Ack`.

## 3. Content types

| Direction | Types |
|---|---|
| Requests | `application/json`; file uploads use `multipart/form-data` |
| Responses | `application/json`; analysis/chat endpoints return `text/event-stream` (SSE); case export optionally `text/markdown`; appointment dossier optionally `application/pdf` (§8.11) |
| Errors | always `application/json`, shape `{"detail": <string or object>}` |

Character encoding is UTF-8 throughout. All timestamps are ISO 8601 strings
(naive UTC as produced by the database, e.g. `2026-08-25T12:00:00`).

## 4. Authentication and authorization model

**There is no user authentication.** Citizen is local-first software: whoever
can reach the network port is trusted. Do not expose an instance to the public
internet without putting your own authentication proxy in front of it.

Instead, three header-based gates protect integrity and compliance posture:

| Header | Applies to | Value | Effect if missing/wrong |
|---|---|---|---|
| `X-Disclaimer-Ack` | every `/api/v1/*` route except `/meta/disclaimer/version` and `/health` | exact value of `GET /api/v1/meta/disclaimer/version` | `403` `{"error": "disclaimer_required" \| "disclaimer_version_mismatch", ...}` |
| `X-Document-Tag` | document uploads (`POST /ingest`, conversation uploads) when `DEPLOYMENT_MODE=dev` | `synthetic` or `goldset` | `403` `{"detail": {"error": "synthetic_data_only", ...}}` |
| *(startup)* | whole instance | when `DEPLOYMENT_MODE=dev`, startup refuses unless `CITIZEN_SYNTHETIC_DATA_ONLY=true` | process exits at boot |

Exempt from `X-Disclaimer-Ack`: `GET /health`, `GET /robots.txt`,
`GET /api/v1/meta/disclaimer/version`. Everything else under `/api/v1`
requires it.

`GET /robots.txt` returns `User-agent: *\nDisallow: /\n` on dev instances,
`Allow: /` otherwise. Responses additionally carry no-index headers
(`X-Robots-Tag`) on dev instances.

## 5. Conventions

### 5.1 Error format

All errors are JSON. FastAPI validation failures use the framework's native
shape; application errors use `HTTPException` with a string or structured
`detail`.

```json
// Validation error (422)
{"detail": [{"loc": ["body", "text"], "msg": "...", "type": "..."}]}

// Application error — simple form (400/403/404/409/415/500)
{"detail": "Case not found"}

// Application error — structured form (used by analyze/corpus/guards/modules)
{"detail": {"error": "corpus_not_ready", "message": "...", "areas": {...}}}
{"detail": {"error": "MODULE_NOT_ENABLED", "message": "...", "legal_areas": ["mietrecht"], "action": "..."}}
```

The disclaimer middleware uses a bare object (not wrapped in `"detail"`):

```json
{"error": "disclaimer_version_mismatch",
 "required_version": "v3.0.0",
 "acknowledged_version": "v9.9.9"}
```

### 5.2 Error code catalog

| HTTP | Where | Meaning |
|---|---|---|
| 400 | ingest, analyze, cases, intake, documents, presets, ocr | missing/empty field, oversized file (> `MAX_FILE_SIZE_MB`, default 25 MB), OCR failure, invalid UUID string, empty text |
| 403 | all `/api/v1` (middleware) | missing/mismatched `X-Disclaimer-Ack` |
| 403 | upload routes on dev instances | missing/invalid `X-Document-Tag` (`synthetic_data_only`) |
| 404 | cases, conversations, corpus jobs, goldset, intake, eval reports | unknown resource id |
| 400 | `PUT /cases/{case_id}/dossier/chronology` | `invalid_chronology_update` — unknown entry id, bad status/date, unknown or invalid fact |
| 404 | `GET /cases/{case_id}/dossier` | `dossier_not_built` — the case exists but no dossier was built yet |
| 404 | `/modules/{module_id}*` | `MODULE_UNKNOWN` — no installed module has this id; `goldset_not_declared` — the module ships no goldset; `erratum_unknown` — the module declares no erratum with this id |
| 409 | `POST /analyze` | `corpus_not_ready` — a selected legal area has no corpus chunks |
| 409 | intake `message` | interview turn limit reached |
| 415 | `POST /ingest` | unsupported MIME type (allowed: PDF, JPG, PNG, TXT, HTML, EML) |
| 422 | `POST /analyze` | `MODULE_UNKNOWN` — a `legal_areas` value no installed module (or the core procedural library) serves |
| 422 | `POST /analyze` | `MODULE_NOT_ENABLED` — a `legal_areas` value whose module is installed but not enabled in this deployment (`enabled: false` in `GET /modules`) |
| 422 | everywhere | FastAPI request-validation failure (`detail` is a list, not an object) |
| 404 | `/modules/{module_id}/plain`, `/meta/disclaimer/plain`, `/meta/privacy` | `PLAIN_LANGUAGE_UNAVAILABLE` — the module ships no plain-language copy, or the core has no copy in the requested language (`available` lists the core languages) |
| 422 | `POST /analyze`, `…/plain`, `/meta/disclaimer/plain`, `/meta/privacy` | `PLAIN_LANGUAGE_INVALID` — a language key is malformed (allowed form: `de`, `de-LS`, `en`, two lowercase letters with optional `-LS`) or more than 6 were requested; `values` lists the offending keys |
| 500 | `…/plain` | `plain_copy_invalid` — a declared copy file is invalid (module defect; the offline gate `python -m eval.plain_eval` catches it before release) |
| 503 | `/meta/disclaimer/plain`, `/meta/privacy` | `plain_copy_stale` — the core plain-language copy summarises another disclaimer/disclosure version than the running one; it is refused rather than shown |
| 500 | anywhere | unrecoverable internal error; detail string present |

SSE streams signal errors **inside the stream** as a final
`data: {"error": "...", ...}` event (see §7) — the HTTP status stays 200 once
streaming has begun.

### 5.3 Pagination

There is **no pagination**. List endpoints return bounded result sets
(cases: most recent 100 completed; conversations: recent list; eval reports:
all files in the results directory). Clients should not expect cursor/page
parameters.

### 5.4 Rate limits

**No application-level rate limiting is active.** A token-bucket middleware
(`app/middleware/rate_limit.py`, settings `RATE_LIMIT_REQUESTS` /
`RATE_LIMIT_WINDOW`) exists but is not mounted. Deployments behind nginx may
impose their own limits there. Agentic clients should self-throttle:
LLM-backed endpoints run multi-second to multi-minute workloads.

### 5.5 Long-polling and webhooks

None. The only asynchronous operation is corpus update, which uses
request-then-poll against an in-memory job store (§8.4). There are no
webhooks.

---

## 6. Service-level endpoints

### 6.1 `GET /health`

Liveness probe (used by Docker healthcheck). No disclaimer header needed.

```json
// 200
{"status": "ok", "version": "v2.0.0"}
```

### 6.2 `GET /robots.txt`

Returns `text/plain` robots policy (Disallow on dev instances).

---

## 7. Analysis pipeline

### 7.1 `POST /api/v1/analyze`

Run the full evidence-constrained analysis pipeline on a document text.
Response is a **Server-Sent Events stream** (`text/event-stream`).

**Request**

```json
{"text": "<document text>",
 "legal_areas": ["sozialrecht"],
 "intake_session_id": null}
```

- `text` (required, non-empty): the normalized input document.
- `legal_areas` (optional; GUI/desktop clients
  must send their explicit chosen/restored scope): JSON array or
  comma-separated string (the array
  form is accepted since WP-95; before, only the string form passed request
  validation). Values drawn from
  the area keys of the installed modules (e.g. `sozialrecht`, `erbrecht`,
  `schenkungsrecht`, `familienrecht`, `andere`; since WP-94 the key set is
  module data, no longer a DB enum — the stored case records each key's
  module id and module version). Triggers per-area retrieval and area-specific
  prompts.
  Each value resolves to the module that owns it (legacy key
  `schenkungsrecht` → module `erbrecht`, `verwaltungsrecht` → core procedural
  library). An omitted/empty list resolves to no legal module. After existing
  input/privacy checks, empty scope, procedural-only scope or a selection
  containing a module without a prompt profile produces deterministic
  preparation and a selection-required result, without legal inference or
  corpus retrieval. No unknown/disabled module is replaced. The `calculation_check`
  stage and the legal-regime banner run the **resolved modules'** calculators
  and regime providers: only `sozialrecht` ships them (since WP-93). A request
  whose areas resolve to no such module gets `calculation_check` with an empty
  `calculations_found` and a summary stating that no deterministic calculation
  check is available (previously the SGB II check ran for every area). Payload
  shape unchanged.
  Every value is validated before anything runs (WP-95): unknown →
  `422 MODULE_UNKNOWN`, module installed but not enabled →
  `422 MODULE_NOT_ENABLED` (see §5.2; `GET /api/v1/modules` lists ids and
  enablement). Since WP-95 an unknown value no longer surfaces as
  `409 corpus_not_ready`.
- `intake_session_id` (optional): UUID linking a preceding intake interview.
- `plain_languages` (optional, core 3.4.0, WP-122): JSON array or
  comma-separated string of plain-language keys (`de`, `de-LS`, `en`). When
  present, the terminal summary event carries `plain` (below); when absent,
  the terminal event is unchanged. A malformed key → `422
  PLAIN_LANGUAGE_INVALID` before streaming starts.

**Event stream** — each event is a line pair `data: {json}\n\n`:

| `stage` | `status` | payload highlights |
|---|---|---|
| `corpus_health` | `ok` \| `warning` | `total_chunks`, `total_sources`, `warnings[]` |
| `ocr_quality` | `info` | OCR quality report of the input |
| `normalization` | `running` → `complete` | `text_length`, `duration_ms` |
| `classification` | `running` → `complete` | detected issues |
| `decomposition` | `running` → `complete` | generated questions; `legal_regime` `{regimes, as_of, end, source}` when a module ships a regime provider (prompt set 3.0.0: the reference date comes from the document — benefit period or letter date — and `source` says which, or that today's date was used) |
| `retrieval` | `running` → `complete` | retrieved chunk metadata |
| `construction` | `running` → `complete` | claims with confidence scores; streaming tokens appear as separate stream events |
| `verification` | `running` → `complete` | verified claims incl. `evidence_chunk_id`, `evidence_quote` |
| `generation` | `running` → `complete` | `final_output` sections |
| `adversarial_review` | `running` → `complete` | counter-analysis: `review_count`, `key_risks` (populated since prompt set 3.0.0 — before, the review output was discarded and both were always empty; shape unchanged) |
| `calculation_check` | `running` → `complete` | arithmetic verification |
| *(all LLM stages)* | `complete` | `prompts[]` (prompt set 3.0.0, additive): `{id, version, sha256}` of each system prompt the stage sent — `classification`/`decomposition`, `construction`, `verification`, `adversarial_review`, `calculation_check`; recorded in the stage audit log (`stages[].output_snapshot`) |
| *(final)* | — | `{"session_id", "sections": [...], "final_output": {...}, "case_run_id": "<uuid>", "disclosure": {...}, "provenance": {...}, "resolved_modules": [...], "plain": {...}}` — `resolved_modules` only when the request carried a non-empty `legal_areas`; `plain` only when it carried `plain_languages` |

**Selection-required preparation (D-070):** with no usable legal module
profile, OCR-quality and pseudonymization guards remain active; normalization
runs deterministically. The stream emits `normalization` progress, a
`generation` completion containing the deterministic output for case persistence, and
`{"stage":"module_selection","status":"required","payload":{"error":
"MODULE_SELECTION_REQUIRED","legal_areas":[]}}`, then the ordinary terminal
summary. `final_output` contains the prepared facts and a fixed selection
instruction, with no legal assessment, draft or calculated amounts. No
classification, embeddings, legal retrieval or legal model calls run.
An empty selection has empty module provenance; procedural-only scope likewise
names no module. A mixed selection containing a profile-less module is not
silently reduced to its usable subset. Explicit module profile inheritance is
respected. Unknown/disabled keys still fail validation before processing.

The final summary event embeds two Art. 50 (VO (EU) 2024/1689) objects:
`disclosure` (`{version, must_display_before: "results", texts: {de, en}}`) —
the consuming client MUST display `texts[lang]` to the natural person before
presenting any AI-generated result — and `provenance`
(`{spec_version: "citizen-provenance-v1.1", generator: "citizen", app_version,
model_profile, timestamp_utc, deployment_mode, modules}`). Both are always
present; error events carry neither.

**Provenance spec `citizen-provenance-v1.1`** (WP-96, D-059; additive to
v1.0 — the six v1.0 fields are unchanged, `spec_version` reads `-v1.1`):
`modules` lists the legal-area modules that produced the content, in request
order, each `{id, version, parameter_set}`:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | module id (a legacy alias such as `schenkungsrecht` names its owning module `erbrecht`) |
| `version` | string | module semver at generation time |
| `parameter_set` | string \| null | pinned legal-parameter set: `"<module version>+<latest valid_from>"`, e.g. `"1.2.0+2026-01-01"`; `null` for a module without parameters |

Resolution follows the explicitly supplied area keys. No/empty `legal_areas`
produces `[]`; omission selects no module. Keys
served by the core procedural library (`verwaltungsrecht`) add no
module, so a procedural-only request yields `[]`. If a field cannot be
determined it reads `"unknown"` (never an error); if the modules cannot be
resolved at all, the list is `[{"id": "unknown", "version": "unknown",
"parameter_set": "unknown"}]`. Every surface that carries `provenance` uses
this same shape (§7.2, §8.5, §8.6).

`resolved_modules` (WP-95) has one entry per requested `legal_areas` value,
in request order:

```json
[{"legal_area": "schenkungsrecht", "module_id": "erbrecht", "module_version": "0.2.0",
  "legacy_alias": true, "enabled": true},
 {"legal_area": "verwaltungsrecht", "module_id": null, "module_version": null,
  "legacy_alias": false, "enabled": true}]
```

**`plain` (core 3.4.0, WP-122, spec `citizen-plain-v1.0`)** — the
plain-language finding, `{"spec_version": "citizen-plain-v1.0", "languages":
["de", "en"], "finding": <finding> | null}`. `finding` is `null` when none
of the request's modules ships plain-language copy, and `plain` itself is
`null` if rendering failed (logged; the analysis result is still delivered).
The finding shape is described in §8.13. Deadlines are not part of this
event (the pipeline computes none); use `GET /cases/{case_id}/plain`.

`module_id: null` marks a key served by the core procedural library (no
module). The same entry shape appears on intake and preset responses (§8.2,
§8.8), where `enabled: false` warns that `/analyze` would answer
`422 MODULE_NOT_ENABLED` for that key.

Terminal error event instead of the summary:

```json
{"error": "pipeline_failed", "detail": "...", "session_id": "..."}
```

**Example**

```
POST /api/v1/analyze
X-Disclaimer-Ack: v3.0.0
Content-Type: application/json

{"text": "Bescheid vom Jobcenter ... Kürzung ... § 31 SGB II ...", "legal_areas": ["sozialrecht"]}
```

```
data: {"stage":"normalization","status":"complete","payload":{"text_length":722,"duration_ms":0}}

data: {"stage":"classification","status":"complete","payload":{"issues":["SGB II § 31"]}}

data: {"stage":"generation","status":"complete","payload":{"final_output":{"sachverhalt":"...","ergebnis":"..."}}}

data: {"session_id":"…","sections":["sachverhalt","…"],"final_output":{…},"case_run_id":"…","disclosure":{"version":"1.0",…},"provenance":{"spec_version":"citizen-provenance-v1.1",…,"modules":[{"id":"sozialrecht","version":"1.2.0","parameter_set":"1.2.0+2026-01-01"}]}}
```

**Errors before streaming starts:** `400` (missing/empty `text`),
`404` (unknown `intake_session_id`), `422` `MODULE_UNKNOWN` /
`MODULE_NOT_ENABLED` (structured body, §5.1), `409` structured body:

```json
{"detail": {"error": "corpus_not_ready", "legal_areas": ["erbrecht"],
            "missing_source_types": ["bgb"], "action": "POST /api/v1/corpus/update …"}}
```

**Timeout chain (D-017):** nginx proxy ≤ 540 s > pipeline budget
(`PIPELINE_TIMEOUT_SEC`, default 480 s) > sum of per-call stage timeouts
(435 s). Clients should keep the connection open up to ~8 minutes.

### 7.2 Case Chat — `POST /api/v1/cases/{case_id}/chat`

SSE chat grounded in a completed case run. Body `{"content": "..."}`.
Events: streaming token events then
`data: {"type": "done", "case_id": "...", "full_response": "...", "disclosure": {...}, "provenance": {...}}`
— the two Art. 50 objects as in §7.1 (added by WP-96, D-059; additive).
`provenance.modules` names the modules of the case's recorded `legal_areas`.
For cases without recorded areas the backend still uses its legacy fallback;
removing that implicit selection is part of the first TODO (§0). Error events
`{"error": "case_chat_failed" | "service_unavailable"}` carry neither object.
The user message and assistant reply are persisted into the case's
`chat_history`.

### 7.3 Targeted re-evaluation — `POST /api/v1/cases/{case_id}/reevaluate`

Re-run one pipeline stage for an existing case. Body
`{"stage": "<stage name>", "context": "free-text hint"}`. SSE response;
records the re-evaluation in the case's `user_edits`.

---

## 8. Reference data: endpoint catalog

Every route requires `X-Disclaimer-Ack` unless noted. Path parameters are
UUIDs unless stated otherwise.

### 8.1 Ingestion & OCR

#### `POST /api/v1/ingest`

multipart/form-data: `file` (required) — PDF/JPG/PNG/TXT/HTML/EML.
Headers: `X-Disclaimer-Ack`, plus `X-Document-Tag` on dev instances.

```json
// 200
{"text": "normalized UTF-8 content of the document"}
```

Errors: `400` (too large / OCR failed), `403` (guards), `415` (bad MIME).

#### `GET /api/v1/ocr/assess?text=<url-encoded text>`

Assesses extracted-text quality.

```json
// 200
{"score": 0.82, "level": "good", "issues": [], "warnings": [],
 "ocr_artifacts_detected": false, "readable_words_pct": 91.2,
 "language_detected": "de", "recommendations": []}
```

Errors: `400` (empty or >100 000 chars).

### 8.2 Intake interviews

Multi-turn pre-analysis interview. State machine: active → done.

#### `POST /api/v1/intake/start`

```json
// request
{"session_id": "optional-client-id", "initial_text": "Bescheid erhalten…", "max_turns": 8}
```

max_turns must be 2–12. Returns the created session (see GET below):
`{"id", "session_id", "state": "active", "turn_count": 0, "messages": [...],
"question": "<first LLM question>"}`. Errors: `400`.

#### `POST /api/v1/intake/{intake_id}/message`

Body `{"message": "..."}` → updated session state; when the LLM decides the
interview is complete, state becomes `done` and the payload carries the
extracted `intake_result`. Errors: `400`, `409` (turn limit).

Every intake session response (start, message, get, restart, confirm) also
carries `resolved_modules` (WP-95; entry shape in §7.1) for the determined
`primary_area` and `secondary_areas` — `[]` while no area is determined.

#### `GET /api/v1/intake/{intake_id}` — current session or `404`.
#### `POST /api/v1/intake/{intake_id}/restart` — abandon & reset.
#### `POST /api/v1/intake/{intake_id}/confirm` — force-finalise, returns `IntakeResult`:

```json
{"legal_areas": ["sozialrecht"], "summary": "...",
 "key_facts": {...}, "open_questions": []}
```

### 8.3 Cases (analysis results)

#### `GET /api/v1/cases`

Most recent 100 completed case runs.

```json
[{"id": "<uuid>", "session_id": "<uuid>", "title": "...", "status": "completed",
  "created_at": "...", "updated_at": "...", "input_preview": "first 100 chars...",
  "legal_areas": [{"legal_area": "sozialrecht", "is_primary": true}]}]
```

#### `GET /api/v1/cases/{case_id}`

Full case: adds `input_text`, `final_output` (merged generation +
`adversarial_*` + `calculation_*` keys), `stages[]` (audit log entries),
`claims[]` each with `evidence_bindings[]` (`chunk_id`, `quote_excerpt`,
`binding_strength`), `chat_history`, `user_edits`. `404` if unknown.
Since core 3.2.0 the `calculation_check` stage's `output_snapshot` also holds
`result` (the module calculators' full result, without `legal_snapshot`) for
cases analysed from then on; it feeds the dossier (§8.11) and is not copied
into `final_output`, whose keys are unchanged. `user_edits.dossier` holds the
dossier confirmation state (§8.11).

#### `DELETE /api/v1/cases/{case_id}` → `{"status": "deleted", "id": "..."}`, `404` if unknown.

#### `POST /api/v1/cases/{case_id}/claims`

Body `{"claim_text": "...", "confidence_score": 0.8, "claim_type": "fact"}`.
Returns the created claim object. `claim_text` non-empty required; `400`
otherwise; `404` unknown case.

#### `PATCH /api/v1/cases/{case_id}/claims/{claim_id}`

Body: any of `{"claim_text", "confidence_score"}`. Returns the updated claim;
records the edit in `user_edits.edited_claims`. `404` unknown.

#### `POST /api/v1/cases/{case_id}/adjudicate`

```json
{"target_type": "claim", "target_id": "<claim uuid>", "status": "agreed", "note": "..."}
```

`target_type` ∈ {`claim`,`section`}; `status` ∈ {`agreed`,`disputed`}.
For sections, `target_id` is the section key (e.g. `ergebnis`). Returns the
adjudicated object; records in `user_edits.section_adjudications` for
sections. Errors: `400`, `404`.

#### `GET /api/v1/cases/{case_id}/export?format=json|markdown`

Downloads the full case. `format=json` (default) → `application/json`
attachment; `format=markdown` → `text/markdown` attachment with German
headings (Eingabetext, Ergebnisse, Ansprüche/Claims).
Header `Content-Disposition: attachment; filename="case_...".json|.md`.

Targeted case re-evaluation and case chat use the case's recorded
`legal_areas`; an unscoped old case does not acquire a module implicitly.
Without a usable profile, re-evaluation yields an SSE error
`MODULE_SELECTION_REQUIRED` before executing stages. Case chat returns the
same deterministic selection-required `done` response as conversation chat.

### 8.4 Corpus management

Legal source ingestion (scrape → chunk → embed → upsert) runs as background
jobs with polling status. The job store is **in-memory**: after a restart old
job ids are gone (`404`).

#### `POST /api/v1/corpus/update` → `202`

Optional body `{"sources": ["sgb2", "sgbx", "weisung", "bsg", "bgb"]}`
(one-shot override; persisted selection unaffected). Unknown keys are ignored.

```json
// 202
{"job_id": "<uuid>", "status": "queued"}
```

Source precedence: a one-shot `sources` list (including `[]`) overrides the
saved runtime selection for that job; otherwise a saved runtime selection
wins over `CORPUS_SOURCES`. With neither configured, the effective list is `[]`.
A saved empty selection stays empty; unknown saved source keys are reported in
logs and filtered out, never replaced by another module's sources. An empty job
finishes with zero scraped chunks and makes no embedding calls. Existing corpus
storage is installation-wide and is not a GUI session record. Source catalog
recommendation metadata is not a selected module or an ingestion instruction.

#### `GET /api/v1/corpus/status/{job_id}`

```json
{"job_id": "...", "status": "queued|running|completed|failed",
 "substage": "scraping|embedding|null",
 "chunks_scraped": 120, "chunks_processed": 80, "chunks_embedded": 64,
 "chunks_upserted": 48}
```

Poll recommendation: every 2–5 s until `completed`/`failed`. Full corpus runs
take up to 30 min (`CORPUS_INGESTION_TIMEOUT_SEC`). `404` unknown job.

#### `GET /api/v1/corpus/health`

```json
{"total_chunks": 8631, "total_sources": 4, "is_healthy": true,
 "sources": [{"type": "sgb2", "chunk_count": 5120, "last_updated": "..."}],
 "warnings": ["Konfigurierte Quellen nicht im Corpus: bgb."]}
```

#### `GET /api/v1/corpus/available-sources`

Catalog of known sources with metadata:
`[{key, name, description, tooltip, has_scraper, recommended, active}]`.

#### `GET /api/v1/corpus/sources` → `{"sources": [...], "is_runtime_override": bool}`
#### `PUT /api/v1/corpus/sources` — persist selection. Body `{"sources": [...]}` → same shape as GET.

### 8.5 Conversations (chat-first workflow)

Conversations bundle chat messages with attached documents. If the **first**
user message follows document attachment, the full analysis pipeline executes
and its result becomes the assistant message; later messages use RAG chat.

#### `POST /api/v1/conversations` — multipart/form-data: optional `title`, optional `file`
Returns conversation detail (below). Upload errors → `400`; dev-tag guard → `403`.

#### `GET /api/v1/conversations` — list of summaries:
```json
[{"id": "...", "title": "...", "created_at": "...", "updated_at": "...",
  "message_count": 3, "document_count": 1}]
```

#### `GET /api/v1/conversations/{conversation_id}` — detail incl. `messages[]` and `documents[]`. `404` if unknown.

#### `DELETE /api/v1/conversations/{conversation_id}` → `{"status": "deleted", "id": "..."}`

#### `POST /api/v1/conversations/{conversation_id}/messages` — body `{"content": "...", "legal_areas": ["<area key>", ...]}`

`legal_areas` is optional; GUI/desktop clients must pass the complete
chosen/restored session scope on **every** message. The backend does not retain
an implicit conversation module selection or restore a previous request's scope.
It scopes corpus retrieval (including the keyword branch of hybrid search) and selects the
module profile of the chat persona, the areas of a first-message pipeline
run and the modules named in `provenance.modules`. Validated like
`/analyze`: `422` `MODULE_UNKNOWN` / `MODULE_NOT_ENABLED` (same detail
shape), `400` when it is not a list of strings.

SSE response (`text/event-stream`). First-message-with-documents mode emits
pipeline stage events plus a final summary
`{"sections": [...], "final_output": {...}, "disclosure": {...}, "provenance": {...}}`
(the two Art. 50 objects added by WP-96, D-059; additive); otherwise chat/RAG
token events ending with
`{"type": "done", "full_response": "...", "disclosure": {...}, "provenance": {...}}`
(the two Art. 50 objects as in §7.1). Omitted/empty scope yields
`provenance.modules: []`. If no usable profile was selected, chat emits a
`done` event with `selection_required: true` and deterministic `full_response`
asking the person to select a module; no retrieval/inference occurs.
The first-message pipeline uses the deterministic preparation path in §7.1.
Error event:
`{"error": "message_generation_failed", ...}`. `400` empty content, `404`
unknown conversation.

#### `POST /api/v1/conversations/{conversation_id}/documents` — multipart `file`
Processes and attaches a document; returns the document record
(`{"id", "original_filename", "created_at", ...}`). Dev-tag guard applies.

#### `GET /api/v1/conversations/{conversation_id}/documents` — list attached documents.

#### `DELETE /api/v1/conversations/{conversation_id}/documents/{document_id}` → `{"status": "deleted", "id": "..."}`; `404` unknown.

### 8.6 Documents (Widerspruch / Antrag generators)

#### `GET /api/v1/documents/generator-options/{case_run_id}`

Returns the generator options derived from a completed case: available
document types, deadline (Frist) information, reconciliation lines, and
user-data slots. `404` unknown case_run.

#### `POST /api/v1/documents/generate`

```json
{"case_run_id": "<uuid>",
 "doc_type": "widerspruch",            // optional; auto-selected if omitted
 "user_data": {"name": "...", "adresse": "..."}}
```

`doc_type` ∈ {`widerspruch`, `widerspruch_jahresfrist`, `ueberpruefungsantrag_44`,
`akteneinsichtsantrag_25`}. Returns a `GeneratedDocument`:

```json
{"doc_type": "widerspruch", "title": "Widerspruch gegen den Bescheid …",
 "rendered_text": "# Widerspruch\n\nSehr geehrte Damen und Herren, …",
 "slots": [{"key": "anspruch_hoehe", "value": "...", "verified": true,
            "needs_review": false}],
 "generation_metadata": {"selected_by": "auto", "frist_am": "2026-09-14"},
 "provenance": {"spec_version": "citizen-provenance-v1.1", "generator": "citizen",
                "app_version": "3.1.0", "model_profile": "eu-avv",
                "timestamp_utc": "2026-08-07T14:23:00Z", "deployment_mode": "dev",
                "modules": [{"id": "sozialrecht", "version": "1.2.0",
                             "parameter_set": "1.2.0+2026-01-01"}]}}
```

`provenance` is the Art. 50(2) machine-readable marker (§7.1); its `modules`
names the module whose template rendered the draft. There is no
`disclosure` field on documents: the disclosure was already delivered with
the analysis result that preceded generation.

Unverified values render as `[BITTE PRÜFEN: …]` inside `rendered_text`.
Errors: `400` (missing/invalid `case_run_id`, unknown `doc_type`), `404`.

**Template scope (D-070):** `POST /documents/generate` accepts optional
`module_id`; generator options accepts it as a query parameter. Both resolve
eligible template owners from the case's recorded scope. One eligible owner is
unambiguous; multiple eligible owners require an explicit `module_id`. The
provided id must be an eligible canonical module id in the case scope, never
an arbitrary installed module. Generator options also returns `module_id`.

`422` structured errors include `eligible_modules`: `DOCUMENT_MODULE_REQUIRED`
(multiple eligible owners), `DOCUMENT_TEMPLATES_UNAVAILABLE` (none), or
`DOCUMENT_MODULE_NOT_IN_SCOPE` (supplied id is not eligible). A non-string body
`module_id` yields `400`. Unknown/disabled stored scope is surfaced with `422
MODULE_UNKNOWN` / `MODULE_NOT_ENABLED`; no replacement occurs. Internally,
template generators require an explicit module id and parameter-store lookups
require an explicit nonempty domain. Dossier drafts already use explicit owners.

### 8.7 Goldsets & evaluation (Prüfstand)

#### `GET /api/v1/goldset` — manifest + summarized case list (no document texts). Legacy fixture alias serving `GOLDSET_PATH` (currently the Sozialrecht v0.1.0 test corpus), not a session/module selection. Clients selecting a module use `GET /api/v1/modules/{module_id}/goldset` (§8.10).
#### `GET /api/v1/goldset/{case_id}` — full case incl. input document text, expected findings, citations, calculation, traps. `404` unknown id.
#### `POST /api/v1/goldset/{case_id}/analyze` — SSE stream, identical contract to `POST /api/v1/analyze`, using the goldset case's stored input text. Nothing is persisted (no CaseRun).

#### `GET /api/v1/eval/reports`

```json
{"reports": [{"report_id": "run-2026-08-25", "goldset_version": "0.2.0",
              "git_sha": "...", "run_timestamp": "...", "case_count": 10,
              "aggregate": {"issue_recall": 0.9, "citation_precision": 0.95}}]}
```

Reads `*.json` from the configured eval results directory; empty list if absent.

#### `GET /api/v1/eval/reports/{report_id}` — full report (per-case metrics:
issue_recall, citation_precision, calculation_exact_match, frist_exact_match,
assessment_match, quote_verification_rate, latency_ms, errors).
`report_id` is the filename stem restricted to `[A-Za-z0-9_-]`; `400` on other
characters, `404` unknown, `500` corrupt file.

### 8.8 Presets

#### `GET /api/v1/presets` — list of case-type presets:
```json
[{"id": "jobcenter-kuerzung", "name": "Jobcenter – Kürzung",
  "legal_areas": ["sozialrecht"], "description": "..."}]
```
#### `GET /api/v1/presets/{preset_id}` — single preset; `404` unknown.
#### `POST /api/v1/presets/suggest` — body `{"text": "<case description>"}` →
`{"preset_id": "...", "primary_area": "sozialrecht", "secondary_areas": [], "match": "llm", "suggestions": [...], "resolved_modules": [...]}`
(LLM-assisted with deterministic fallback). `match` (prompt set 3.0.0,
additive) says which path produced the suggestion: `"llm"`, or
`"keyword_fallback"` when the model named no catalogue preset (it may
answer "no match"), failed, or returned unparseable output. `400` empty text.
#### `POST /api/v1/presets/apply` — body
`{"preset_id": "...", "session_id": "...", "initial_text": "..."}` →
`{"preset_id", "preset_name", "legal_areas", "primary_area", "enriched_text", "resolved_modules"}`.
`400` missing preset_id; `404` unknown preset. `resolved_modules` (WP-95,
shape in §7.1) covers the preset's `legal_areas` (or the primary area when
the preset lists none).

For `POST /presets/suggest`, no match now returns `preset_id: ""`,
`primary_area` set to the existing catalog catch-all key, `secondary_areas: []`,
`suggestions: []` and `resolved_modules: []`. This suggests no preset and selects
no module; clients must keep the chooser unselected.

Every suggest response includes `suggestions`, an array of
`{preset_id, primary_area, secondary_areas}` alternatives. A unique best keyword
match preserves the existing scalar fields and adds its one suggestion. All
candidates tied for the highest positive keyword score are returned together;
no tie is broken by privileging a module. For a tie the scalar `preset_id` is
empty (no chosen preset), `primary_area` is the catch-all key and
`secondary_areas` is empty; use the `suggestions` array to present alternatives.
`resolved_modules` covers the deduplicated union of the candidates' area keys,
not the catch-all placeholder. For example, `jobcenter testament` suggests both
`sozialrecht-allgemein` and `erbe-mit-testament`, with neither chosen. A valid
LLM suggestion is represented as one candidate, preserving any secondary areas.
Explicit `/presets/apply` behavior is unchanged. Intake and preset routing remain
suggestions; neither loads legal analysis modules.

### 8.9 Meta

The disclaimer middleware does not guard `/api/v1/meta/*`: every meta
endpoint is readable without `X-Disclaimer-Ack` except `meta/disclosure`,
which checks the header itself (D-032). (Documents before core 3.4.0 said all
meta endpoints except `disclaimer/version` needed the header; that never
matched the code.) The plain-language disclaimer and the privacy view are
meant to be shown *before* the person acknowledges.

| Endpoint | Response |
|---|---|
| `GET /api/v1/meta/disclaimer/version` *(no ack needed)* | `{"version": "v3.0.0"}` — `"v"` + version of `DISCLAIMER_DE.md`/`DISCLAIMER_EN.md` (3.0.0 since WP-96; was `v0.1.0`). A bump requires every client to re-acknowledge |
| `GET /api/v1/meta/disclaimer/text` | `{"text": "<HTML disclaimer>", "version": "v3.0.0"}` — since core 3.4.0 the HTML is rendered from the German plain-language core copy pinned to the running disclaimer version (WP-125); before, it was a fixed text that wrongly said uploads are not stored permanently. For structured, multilingual content use `meta/disclaimer/plain` |
| `GET /api/v1/meta/disclaimer/plain?lang=de,de-LS,en` | Disclaimer summary and Art. 50 notice in plain language (WP-125), default `lang=de`: `{"version": "v3.12.0", "disclosure_version": "1.0", "available_languages": ["de", "de-LS", "en"], "texts": {"de": {"language": "de", "bcp47": "de", "register": "buergersprache", "review_status": "draft", "disclaimer": {"title": "…", "points": ["…"], "ack_label": "…", "full_text_note": "…"}, "ai_notice": {"title": "…", "text": "…"}}}, "ack": {"header": "X-Disclaimer-Ack", "value": "v3.12.0", "note": "…"}, "full_text": {"de": "DISCLAIMER_DE.md", "en": "DISCLAIMER_EN.md"}}`. A summary, not a replacement: `disclosure.texts` remain what Art. 50(1) requires the client to show; `ai_notice` is the plain companion. Set the HTML `lang` attribute from `bcp47` (Leichte Sprache is German: `de`). `404 PLAIN_LANGUAGE_UNAVAILABLE`, `422 PLAIN_LANGUAGE_INVALID`, `503 plain_copy_stale` |
| `GET /api/v1/meta/privacy?lang=de` | Effective privacy posture of this installation (WP-125), non-secret settings only: `{"deployment_mode": "self", "synthetic_data_only": false, "inference": {"profile": "eu-avv", "data_residency": "eu-only", "pseudonymization": "required", "avv_status": "signed", "external_hosts": ["openrouter.ai", "…"]}, "storage": {"cases_stored": true, "delete_case": "DELETE /api/v1/cases/{case_id}", "delete_conversation": "DELETE /api/v1/conversations/{conversation_id}", "note": "…"}, "texts": {"de": {"language": "de", "bcp47": "de", "register": "buergersprache", "review_status": "draft", "title": "…", "storage": "…", "deletion": "…", "inference": "<text for the active profile>", "deployment": "<text for the deployment mode>", "residual_risk": "…"}}}`. `inference` is `{"profile": "<name>", "error": "profile_unavailable"}` when the configured profile cannot be loaded. Same error codes as `disclaimer/plain` |
| `GET /api/v1/meta/disclosure` | `{"version": "1.0", "must_display_before": "results", "texts": {"de": "Diese Analyse wurde von einem KI-System erstellt …", "en": "This analysis was produced by an AI system …"}}` — Art. 50(1) notification; cacheable, does not vary by deployment mode |
| `GET /api/v1/meta/version` | `{"api_version": "3.1.0", "disclaimer_version": "v3.0.0", "disclosure_version": "1.0", "modules": {"andere": "0.1.1", …, "sozialrecht": "1.2.0"}}` — `modules` (WP-95) maps every **enabled** module id to its version, sorted by id |
| `GET /api/v1/meta/legal-timestamp` | `{"parameter_freshness": "2026-07-01", "corpus_freshness": "2026-08-01"}` (either may be `null`) |
| `GET /api/v1/meta/active-profile` | `{"profile": "eu-avv", "label": "...", "avv_status": "...", "pseudonymization": true}` |
| `GET /api/v1/meta/deployment-mode` | `{"mode": "dev", "synthetic_data_only": true, "dev": true, "dev_banner": "…" \| null}` |

### 8.10 Modules (legal-area catalog)

Read-only catalog of the installed legal-area modules (WP-95). Module data
comes from the filesystem and is always served; the database-backed fields
`corpus` and `installed_at` are `null` when the database is unreachable.
Enablement follows `ENABLED_MODULES`, else the tier rule of the deployment
mode (`dev`/`self`: `experimental` + `verified`; `provider`: `verified` only).
This controls which installed modules may run; it does not mean those modules
are loaded into the user's session. Present the catalog as peers and obtain
an explicit selection or session restore (first blocking TODO, §0).

#### `GET /api/v1/modules`

WP-130 introduced `schuldnerrecht`; currently approved/supported at 0.2.1 (D-082) (core 3.5.0).
It is available under the existing deployment-tier rules and must be explicitly
selected. Its debt-specific profile, qualified deterministic calculators,
domestic service-based deadlines, draft documents and plain copy use module
API 3.3. The catalog supports its required statutes; ingestion and inference
remain dependent on the installation's configured corpus and inference setup.
The current disclaimer acknowledgement version is `v3.12.0`.

`default_module` and `is_default` have been removed (D-070). This response
contains no module preference. The same applies to MCP `list_modules` and
`get_module`, including both structured and textual JSON results.

```json
{"modules": [
   {"id": "sozialrecht", "version": "1.4.0", "tier": "verified",
    "enabled": true,
    "origin": "in_tree", "declared_tier": "verified",
    "title": {"de": "Sozialrecht", "en": "Social-benefits law"},
    "area_keys": ["sozialrecht"],
    "corpus": {"chunk_count": 1234, "source_types": ["sgb2", "sgbx", "…"],
               "present_source_types": ["sgb2", "…"], "missing_source_types": [],
               "is_ready": true},
    "installed_at": "2026-11-16T10:00:00+00:00"}]}
```

- Order: modules in the order of the area keys they own. The first entry
  has no loading priority and must not be preselected.
- `area_keys`: the `legal_areas` values this module serves (its id plus
  legacy aliases, e.g. `erbrecht` → `["erbrecht", "schenkungsrecht"]`).
- `corpus`: readiness over the union of the area keys' corpus source types —
  same semantics as the `/analyze` pre-flight (`is_ready` is `false` when the
  module expects no source type, e.g. the catch-all).
- `installed_at`: when the running manifest was first synced into the
  database; `null` when no synced row describes the running manifest.
- `origin` (core 3.3.0, WP-112): `in_tree` — shipped and reviewed with the
  core; `entry_point` — an installed package registered in the
  `citizen.modules` entry-point group. Out-of-tree modules are served at
  `tier: "community"` whatever their manifest says (`declared_tier` keeps the
  manifest's value) and are enabled only when `ENABLED_MODULES` lists them.

#### `GET /api/v1/modules/{module_id}`

Since core 3.5.0, `intake_schema` is an additive public JSON Schema object,
or `null` when undeclared. It describes the module's confirmed intake facts
for clients; existing request validation and dev/privacy guards remain in
force. The local read-only MCP module-detail tool exposes the same schema.

The summary fields above plus the public manifest parts:

```json
{"id": "sozialrecht", "…": "…",
 "core_api": ">=3.0,<4.0",
 "scope": {"summary_de": "…", "own_matter_only": true, "out_of_scope": ["…"]},
 "legacy_aliases": [],
 "capabilities": {"deadlines": true, "calculators": true, "regime_provider": true,
                  "document_templates": true, "goldset": true, "dossier": true,
                  "plain_language": true},
 "plain_languages": ["de", "de-LS", "en"],
 "parameter_domain": "sozialrecht",
 "deadlines": [{"id": "widerspruch_sgg_84", "label_de": "Widerspruchsfrist",
                "trigger": "bekanntgabe", "duration": {"days": 0, "months": 1, "years": 0},
                "basis": "§ 84 Abs. 1 SGG", "fristbeginn_basis": "…",
                "bekanntgabe_fiction": "sgbx_37_2", "rollover": "sgg_64_3",
                "missing_rechtsbehelfsbelehrung": {"duration": {"days": 0, "months": 0, "years": 1},
                                                   "basis": "§ 66 Abs. 2 SGG"},
                "severity": "critical", "applies_when": {"document_type": "verwaltungsakt"}}],
 "document_types": [{"id": "widerspruch", "title": "Widerspruch"}],
 "dossier_checklist": {"format": "citizen-module-dossier-v1.0",
                       "checklist": [{"id": "bescheid_vollstaendig", "label_de": "…",
                                      "why_de": "…", "topic": "kernunterlagen",
                                      "required": true}],
                       "questions": [{"id": "frist_bestaetigen", "text_de": "…",
                                      "topic": "fristen"}]},
 "compliance": null,
 "errata": [{"id": "E-2026-001", "published": "2026-11-17",
             "affected_versions": ">=1.0.0,<1.3.0", "fixed_in": "1.3.0",
             "core_versions": ">=3.0.0,<3.2.0", "severity": "critical",
             "component": "deadline", "summary_de": "…", "summary_en": "…",
             "action_de": "…", "action_en": "…", "references": ["DECISIONS.md D-065"]}],
 "updates": [{"serial": 1, "issued_at": "2027-01-15T09:00:00+00:00",
              "applied_at": "2027-01-16T07:12:03+00:00", "key_id": "0123456789abcdef",
              "module_version": "1.4.0",
              "parameters": [{"key": "…", "valid_from": "2027-01-01",
                              "erratum": null, "action": "created"}],
              "corpus_notices": [{"source_type": "sgb2", "summary_de": "…"}]}],
 "parameter_set": "1.4.0+2027-01-01.u1"}
```

File paths and code references of the manifest are not served (only the
`capabilities` flags). `dossier_checklist` is the module's `dossier.yaml`
content — every checklist item and question, each with an optional
`when: {"any_keyword": [...]}` selection rule (§8.11) — or `null` for a module
without dossier data. `compliance` is `null` unless the manifest
declares one (`special_regimes`, `referral`).

Added in core 3.3.0 (P11):

- `errata` (WP-110): the module's published corrections, oldest first —
  `[]` when it declares none. `affected_versions` is a module version range
  (comma-separated comparators); a stored case is affected when the module
  version recorded for it (`case_run_area.module_version`) lies in the range.
  `core_versions` (optional) names the core versions when the defect sat in
  the core. List the affected cases with the route below.
- `updates` (WP-111): signed update feeds applied to this deployment, newest
  first (`[]` none; `null` when the database is unreachable). Each lists the
  parameter identities it wrote (`action`: `created`, `updated`,
  `unchanged`) and its corpus change notices.
Added in core 3.4.0 (P12): `capabilities.plain_language` and
`plain_languages` — the languages of the module's plain-language copy
(`[]` for a module without copy); the copy itself is served by
`GET /modules/{module_id}/plain` (§8.13).

- `parameter_set`: the module's current parameter-set id, as in provenance
  `modules[].parameter_set` — `<version>+<newest valid_from>`, with
  `.u<serial>` appended once update feeds were applied; `null` for a module
  without parameters. `404` `MODULE_UNKNOWN` for an
id that is not installed; disabled modules are served (with
`"enabled": false`).

#### `GET /api/v1/modules/{module_id}/goldset`

The goldset declared by the module manifest, same `goldset`/`cases` shape as
`GET /api/v1/goldset`, plus the module and its evaluation gate:

```json
{"module_id": "sozialrecht", "module_version": "1.4.0",
 "gate": {"rule": "zero_regression", "baseline_report": "eval/results/….json"},
 "goldset": {"id": "…", "version": "0.2.0", "…": "…"},
 "cases": [{"id": "GS-001", "…": "…"}]}
```

May serve a newer goldset version than `/api/v1/goldset` (which follows
`GOLDSET_PATH`). `404` `MODULE_UNKNOWN`, `404` `goldset_not_declared`, `500`
unreadable goldset file.

#### `GET /api/v1/modules/{module_id}/errata/{erratum_id}/cases`

Stored cases that ran with a module version the erratum affects (core 3.3.0,
WP-110), oldest first, one entry per (case, area key):

```json
{"module_id": "sozialrecht", "module_version": "1.4.0",
 "erratum": {"id": "E-2026-001", "affected_versions": ">=1.0.0,<1.3.0", "…": "…"},
 "count": 1,
 "cases": [{"case_id": "…", "legal_area": "sozialrecht", "module_version": "1.2.0",
            "created_at": "2026-11-10T08:00:00+00:00", "title": "…"}]}
```

Matching is semver on the recorded `module_version`; cases stored before
core 3.0.0 recorded no module version and never match. Whether a matched
case is actually affected depends on the erratum's `summary_de`/`action_de`
(e.g. only letters posted before a date). `404` `MODULE_UNKNOWN`, `404`
`erratum_unknown`.

### 8.11 Appointment dossier (Mandatsvorbereitung, roadmap P10)

The dossier is what the person takes to an appointment with an advice
centre or a lawyer: a chronology of the facts, a checklist of documents to
bring, the deadline banner, deterministic calculation results, the
analysis' statements with verified quotes, questions for the appointment,
and an action draft as annex. JSON validates against the JSON Schema
`citizen-dossier-v1.0` (`app/dossier/citizen-dossier-v1.0.schema.json`); the
PDF is rendered locally from the same JSON and embeds it.

**Where the content comes from.** Deadlines come only from the Fristen core
evaluating the case modules' deadline specs — never from model output.
The chronology is a deterministic date extraction from the analysed text and
the documents attached to the case (conversation uploads with this
`case_run_id`), confirmed by the person. Checklist and questions are module
data (`dossier.yaml`, selected by keyword). Calculations are the module
calculators' engine fields only (no model commentary). `evidence` (claims)
and `drafts` are AI-derived; the dossier therefore carries `disclosure` and
`provenance` (`citizen-provenance-v1.1`) like every AI-output surface.

#### `GET /api/v1/cases/{case_id}/dossier/chronology`

Every chronology proposal with the person's current decision, plus the
confirmed facts:

```json
{"case_id": "<uuid>",
 "entries": [{"entry_id": "chr-1a2b3c4d5e6f", "date": "2026-07-06",
              "kind": "document_date", "label_de": "Datum des Schreibens",
              "status": "proposed",
              "source": {"document": "case_input", "label": "Analysierter Text",
                         "line": 2, "excerpt": "Essen, 06.07.2026"},
              "module_id": null, "note": null}],
 "facts": {}}
```

`status` ∈ {`proposed`, `confirmed`, `rejected`, `user_added`}; a corrected
entry also carries `original_date`. `kind`: core kinds `document_date`,
`period_start`, `period_end`, `mentioned`, `user_event`, plus module cue
kinds (Sozialrecht e.g. `antrag`, `termin`, `zugang`). `source.document` is
`case_input` or `conversation_document:<uuid>`. Entry ids are stable while
the source text is unchanged. `404` unknown case.

#### `PUT /api/v1/cases/{case_id}/dossier/chronology`

Replaces the whole confirmation state (send everything you want kept):

```json
{"entries": [{"entry_id": "chr-1a2b3c4d5e6f", "status": "confirmed"},
             {"entry_id": "chr-…", "status": "confirmed", "date": "2026-07-07",
              "label_de": "…", "note": "…"},
             {"entry_id": "chr-…", "status": "rejected"}],
 "added": [{"date": "2026-07-10", "label_de": "Brief erhalten", "kind": "zugang",
            "note": "optional"}],
 "facts": {"bescheid_datum": "2026-07-06", "aufgabe_zur_post": "2026-07-06",
           "bekanntgabe_tatsaechlich": null, "rbb_status": "korrekt",
           "ist_verwaltungsakt": true, "bundesland": "NW"}}
```

All keys optional. `rbb_status` ∈ {`korrekt`, `fehlerhaft`, `fehlt`};
`bundesland` is a two-letter Land code (`NW`, `BY`, …). Returns the same shape
as the GET. Stored in `case_run.user_edits.dossier`; other `user_edits` keys
are kept. `400` `invalid_chronology_update`, `404` unknown case.

**Deadline inputs for Bekanntgabe-based rules.** `facts.bescheid_datum` wins; otherwise the confirmed
`document_date` entry gives a `computed` deadline, an unconfirmed one only a
`provisional` deadline, none at all `missing_input`. Unset facts take the
conservative reading and are listed per deadline in `assumptions`
(Rechtsbehelfsbelehrung correct, Aufgabe zur Post = letter date, treated as a
Verwaltungsakt, Bundesland = Fristen-core default).

**Receipt/event rules (core 3.6.0 / module API 3.4).** Additive fact keys:
`zugang_tatsaechlich` and `ereignis_datum` (explicit ISO dates),
`qualifikationen` (up to 64 module-declared boolean confirmations, keys matching
`[a-z][a-z0-9_]{0,63}`), `feiertagskalender_bestaetigt` (boolean), and
`feiertage_zusaetzlich` (up to 366 ISO dates for local holidays). Null qualification values and a null calendar confirmation normalize to
unknown/absent; they never satisfy a required confirmation. No letter date or
Bekanntgabe fact supplies receipt/event inputs. A different explicit document
type is `not_applicable`; missing date/type/required qualification is
`missing_input`. BGB rollover requires explicit Bundesland and confirmed local
holiday coverage. Backwards periods do not roll forward. Civil statewide
calendar support begins in 2024; earlier dates require individual review.

For tenancy, `miet_zustimmung` and `miet_betriebskosten_einwendung` end at the
second/twelfth calendar month's end after confirmed receipt, with applicable
BGB rollover. `miet_sozialwiderspruch` runs backwards from confirmed tenancy
end and requires `widerspruchshinweis_rechtzeitig` and
`ordentliche_kuendigung`. `miet_schonfrist` uses confirmed domestic service and
requires `zahlungsverzug`, `keine_schonfrist_letzte_zwei_jahre` and
`rechtshaengigkeit_bestaetigt`. These are qualified preparation checks; they
establish neither notice validity nor cure of a separate ordinary termination.

**Service-based rules (core 3.5.0 / module API 3.3).** Additive fact keys:
`zustellung_tatsaechlich` (confirmed actual service ISO date), `document_type`
(module-declared document slug) and `zustellungsart` (`inland`, `ausland` or
`oeffentlich`). These are optional in the general contract but required to
compute a rule that declares them. Missing facts or an unsupported service
mode yield `missing_input`, never a letter-date or postal-fiction substitute.
Service rules with holiday rollover also require an explicit `bundesland`;
they do not inherit the default Land used by legacy Bekanntgabe rules.
An explicitly different document type yields `not_applicable` for that rule.
These court rules do not inherit Verwaltungsakt assumptions or automatic
Rechtsbehelfsbelehrung extensions. The input may omit `bescheid_datum` when
the actual service date is supplied. For example:

```json
{"facts":{"zustellung_tatsaechlich":"2026-11-02",
 "document_type":"vollstreckungsbescheid","zustellungsart":"inland",
 "bundesland":"NW"}}
```

The domestic rule returns 2026-11-16. The Mahnbescheid's initial two-week
action period is not an absolute cut-off; module copy explains § 694 ZPO.

#### `POST /api/v1/cases/{case_id}/dossier?format=json|pdf`

Builds the next revision (1, 2, …) from the current case data and
confirmation state, stores it, and returns it with `201`.

`format=json` (default):

```json
{"case_id": "<uuid>", "revision": 2, "schema_version": "citizen-dossier-v1.0",
 "content_sha256": "<sha256 of the dossier's canonical JSON>",
 "created_at": "…",
 "dossier": {
   "schema_version": "citizen-dossier-v1.0", "revision": 2, "generated_at": "…",
   "case": {"case_id": "…", "title": "…", "created_at": "…",
            "legal_areas": ["sozialrecht"],
            "modules": [{"id": "sozialrecht", "version": "1.3.0", "title_de": "Sozialrecht"}]},
   "notice": {"de": "…keine Rechtsberatung…", "disclaimer_version": "v3.0.0"},
   "sections": {
     "chronology": {"entries": [/* as above, without rejected */],
                    "counts": {"proposed": 2, "confirmed": 1, "user_added": 1, "rejected": 1}},
     "document_checklist": {"items": [{"id": "…", "module_id": "sozialrecht",
                                       "modules": ["sozialrecht"], "label_de": "…",
                                       "why_de": "…", "topic": "…", "required": true}]},
     "deadlines": {"facts_used": {"bescheid_datum": "2026-07-06", "…": "…"},
                   "items": [{"module_id": "sozialrecht", "spec_id": "widerspruch_sgg_84",
                              "label_de": "Widerspruchsfrist", "severity": "critical",
                              "basis": "§ 84 Abs. 1 SGG", "status": "computed",
                              "frist_typ": "monat", "bekanntgabe": "2026-07-10",
                              "frist_ende": "2026-08-10", "rollover_applied": false,
                              "oq1_flag": false, "oq1_alternate_ende": null,
                              "explanation_de": "…", "assumptions": ["…"], "inputs": {}}],
                   "earliest_frist_ende": "2026-08-10"},
     "calculations": {"status": "available", "summary": {"total_discrepancies": 1,
                      "total_amount_eur": 48.0, "direction": "zulasten"},
                      "items": [{"label": "…", "relevant_rule": "…", "deterministic_result": 338.0,
                                 "computation_detail": "…", "authority_values": {"authority": 290.0},
                                 "discrepancy_found": true, "discrepancy_amount_eur": 48.0,
                                 "discrepancy_direction": "zulasten"}]},
     "evidence": {"items": [{"claim_id": "…", "claim_text": "…", "claim_type": "fact",
                             "confidence_score": 0.9, "verification": "exakt",
                             "user_adjudication": {"status": "disputed"},
                             "bindings": [{"quote_excerpt": "…", "binding_strength": 0.95,
                                           "source": "SGB II > § 11b"}]}]},
     "questions": {"items": [{"id": "…", "module_id": "sozialrecht", "modules": ["sozialrecht"],
                              "text_de": "…", "topic": "…", "origin": "module"}]},
     "drafts": {"items": [{"module_id": "sozialrecht", "document_type": "widerspruch",
                           "title": "…", "rendered_text": "…", "review_slots": 3,
                           "warnings": ["…"]}]},
     "export": {"formats": ["json", "pdf"], "pdf_attachments": ["dossier.json", "provenance.json"]}},
   "warnings": ["…"],
   "disclosure": {"version": "1.0", "must_display_before": "results", "texts": {"…": "…"}},
   "provenance": {"spec_version": "citizen-provenance-v1.1", "…": "…"}}}
```

- Deadline `status` ∈ {`computed`, `provisional`, `not_applicable`,
  `missing_input`}; `frist_ende` is `null` unless a deadline runs.
  `not_applicable` with `frist_typ: "kein_va"`: the letter is no
  Verwaltungsakt (person-confirmed fact).
- `calculations.status`: `available` (line items), `summary_only` (cases
  analysed before core 3.2.0: counts only), `none`.
- `questions[].origin`: `module` or `disputed_claim` (one question per claim
  the person marked `disputed` via `/adjudicate`).
- Claim texts and quotes are depseudonymized with the case's PII mapping —
  the dossier is the person's own document.
- `drafts`: one draft from the first case module with document templates,
  chosen by the module's selection table from the critical deadline; unbound
  slots stay `[BITTE PRÜFEN: …]`.
- Modules without `dossier.yaml` add no checklist/questions; `warnings`
  names them.

`format=pdf`: `application/pdf` attachment
(`dossier_<case_id>_r<revision>.pdf`), print-ready A4, deadline banner first.
Provenance is in a footer line on every page, in the PDF metadata
(`keywords` = provenance JSON, `subject` = schema id + case id) and in two
embedded files: `dossier.json` (the full dossier) and `provenance.json`.

Both formats send headers `X-Dossier-Revision`, `X-Dossier-Sha256`,
`X-Dossier-Schema`. `404` unknown case; `422` other `format` values.

#### `GET /api/v1/cases/{case_id}/dossier?format=json|pdf`

The last built revision, same shape and headers as the POST, status `200`;
the PDF is rendered from the stored JSON. `404` unknown case; `404`
`dossier_not_built` (structured `detail`, with `action`) before the first
POST. Deleting the case deletes its dossiers.

### 8.12 Citations (roadmap P11, WP-114)

#### `POST /api/v1/citations/verify`

Finds German legal citations in a text and checks them against the ingested
corpus. Deterministic (regular expressions + database lookups), read-only,
no LLM, nothing stored — the response is not AI-generated and carries no
disclosure. Body `{"text": "<up to 200000 chars>", "verify": true}`:

```json
{"count": 2, "corpus_checked": true,
 "summary": {"source_not_ingested": 1, "verified": 1},
 "citations": [
   {"kind": "statute", "text": "§ 44 Abs. 1 Satz 2 SGB X", "span": [5, 29],
    "law": "SGB X", "source_type": "sgbx", "paragraphs": ["44"],
    "absatz": "1", "satz": "2", "nummer": null, "ff": false, "article": false,
    "identifier": null,
    "verification": {"status": "verified",
                     "paragraphs": [{"paragraph": "44", "status": "verified"}]}},
   {"kind": "ecli", "text": "ECLI:DE:BSG:2019:…", "span": [40, 72], "law": null,
    "…": "…", "identifier": "ECLI:DE:BSG:2019:…",
    "verification": {"status": "not_ingested"}}]}
```

- `kind`: `statute` (`§`, `§§`, `Art.`), `ecli`, `docket` (BSG docket
  numbers such as `B 4 AS 19/18 R`). `span` is `[start, end)` in characters.
- `paragraphs`: cited §/Art. numbers; ranges as `"11–11b"`. `absatz`/`satz`/
  `nummer` refer to the first cited §.
- `verification.status` — statutes: `verified`, `absatz_not_found`,
  `not_found` (law ingested, § absent: check the citation),
  `source_not_ingested`, `not_in_catalog` (law recognised, corpus carries no
  source; articles of the GG etc.), `no_law` (no recognised law after the §);
  decisions: `decision_found` (with `title`), `decision_not_found`,
  `not_ingested` (no case law ingested).
- `verify: false` or an unreachable database → `verification: null`,
  `corpus_checked: false`. `422` empty or oversized `text`.

### 8.13 Plain language (roadmap P12, WP-122)

Fixed, reviewed copy in Bürgersprache (`de`), Leichte Sprache (`de-LS`) and
plain English (`en`). Nothing here is generated by a language model: the
server selects module copy and fills only whitelisted placeholders —
deadline dates (`{frist_ende}`, `{bekanntgabe}`) from the Fristen core and
the statute `{basis}` from the deadline spec. Dates are spelled out with the
weekday (`Montag, 21. Dezember 2026` / `Monday, 21 December 2026`). Each
language block carries `bcp47` (the HTML `lang` value; `de` for Leichte
Sprache), `register` (`buergersprache`, `leichte_sprache`, `plain_en`) and
`review_status` (`draft` until a human reviewer signed the copy off — roadmap
OQ-3; the installed module copy is now `reviewed` under D-082). Language keys:
`lang` query parameter, comma-separated, default `de`, at most 6.

#### `GET /api/v1/cases/{case_id}/plain?lang=de,de-LS,en`

```json
{"case_id": "…", "spec_version": "citizen-plain-v1.0", "languages": ["de", "en"],
 "finding": {"module_id": "sozialrecht", "category": "teilweise_rechtswidrig",
             "category_term": "teilweise rechtswidrig", "category_source": "ergebnis",
             "texts": {"de": {"language": "de", "bcp47": "de", "register": "buergersprache",
                              "review_status": "reviewed", "title": "…", "text": "…",
                              "next_step": "…"}},
             "missing_languages": []},
 "deadlines": [{"module_id": "sozialrecht", "spec_id": "widerspruch_sgg_84",
                "severity": "critical", "status": "provisional", "frist_typ": "monat",
                "frist_ende": "2026-08-10",
                "texts": {"de": {"language": "de", "bcp47": "de", "register": "buergersprache",
                                 "review_status": "reviewed", "title": "Frist für den Widerspruch",
                                 "text": "Ihre Frist für den Widerspruch endet voraussichtlich am Montag, 10. August 2026. …",
                                 "text_key": "provisional", "action": "…"}},
                "missing_languages": [], "assumptions": ["…"]}],
 "banner": {"module_id": "sozialrecht", "spec_id": "widerspruch_sgg_84"},
 "facts_used": {"bescheid_datum": "2026-07-06", "…": "…"},
 "has_ergebnis": true,
 "disclosure": {…}, "provenance": {…}}
```

- **Deadlines** are evaluated live by the Fristen core from the case's
  current chronology decisions and facts — the same inputs as the dossier
  (§8.11), without building one; a `PUT …/dossier/chronology` shows at once.
  `status` and the date semantics are those of the dossier's deadlines
  section (`computed`, `provisional`, `missing_input`, `not_applicable`).
- **`banner`** names the deadline a client must show first and impossible
  to miss (roadmap WP-121): the critical deadline with status `computed`,
  `provisional` or `missing_input` — a `missing_input` one first (the time
  left is unknown), otherwise the earliest `frist_ende`; `null` when there
  is none.
- **`finding.category`** is read from the opening sentence of the analysis
  `ergebnis` ("Vorläufige Einordnung: <Begriff>.") and matched against the
  module's closed category vocabulary (`GET /modules/{id}/plain`
  `categories`). Anything else falls back to `einordnung_offen` with
  `category_source: "fallback"` — never to reassuring copy. `finding` is
  `null` when no module of the case ships copy; `has_ergebnis: false` means
  the case has no stored analysis text (the finding is then the fallback).
- A language the module does not ship (or a status text that cannot be
  rendered) is listed in `missing_languages`, never silently replaced.
- Carries `disclosure`/`provenance` (Art. 50): the category is derived from
  AI output. `403` without ack, `404` unknown case, `422
  PLAIN_LANGUAGE_INVALID`.

#### `GET /api/v1/modules/{module_id}/plain?lang=…`

The module's copy for caching/offline display; all languages when `lang` is
omitted:

```json
{"module_id": "sozialrecht", "module_version": "1.5.1",
 "spec_version": "citizen-plain-v1.0",
 "available_languages": ["de", "de-LS", "en"],
 "categories": [{"key": "rechtswidrig", "term": "rechtswidrig"}, "…",
                {"key": "einordnung_offen", "term": "Einordnung offen"}],
 "copy": {"de": {"format": "citizen-plain-copy-v1.0", "module": "sozialrecht",
                 "language": "de", "review": {"status": "reviewed", "…": "…"},
                 "findings": {"rechtswidrig": {"title": "…", "text": "…", "next_step": "…"}},
                 "deadlines": {"widerspruch_sgg_84": {"title": "…", "action": "…",
                               "texts": {"computed": "… {frist_ende} …", "…": "…"}}}}},
 "missing_languages": []}
```

Deadline texts here still contain their placeholders; render deadlines via
`/cases/{case_id}/plain` (never fill dates client-side from other sources).
`404 MODULE_UNKNOWN`, `404 PLAIN_LANGUAGE_UNAVAILABLE` (module without copy),
`422 PLAIN_LANGUAGE_INVALID`.

---

## 9. Minimal client checklist

**First implementation task:** complete [TODO.md](TODO.md), step 1, across
backend and GUI/desktop before implementing further legal-area modules. The
startup/session steps below state that requirement; they are not shipped
session-restoration APIs.

1. `GET /api/v1/meta/disclaimer/version` → remember value V.
2. Send `X-Disclaimer-Ack: V` on every subsequent request.
3. Fetch `GET /api/v1/meta/disclosure` (cache by `version`); before presenting
   any AI-generated result or document to a natural person, display
   `texts[lang]` to them (Art. 50(1)) and persist the `provenance` marker
   delivered with each AI-generated payload (Art. 50(2)).
4. On `DEPLOYMENT_MODE=dev` (check `meta/deployment-mode`), add
   `X-Document-Tag: synthetic` to every upload.
5. At GUI/desktop startup, fetch `GET /api/v1/modules` and present all modules
   as peers, with availability/maturity shown separately and none preselected.
   For a returning user, also offer **Restore last session** or a new module
   selection. Restore only on explicit choice; flag unavailable saved modules.
   Deployment enablement is not the saved/selected session scope. Handle
   `422 MODULE_UNKNOWN` / `MODULE_NOT_ENABLED`.
6. Pass the selected/restored `legal_areas` explicitly to `POST /analyze`
   (or conversation first-message) and consume
   the SSE stream; tolerate `running`/`complete` pairs per stage and a terminal
   `final_output` summary event; handle `{"error": ...}` terminal events.
7. For corpus setup, explicitly select sources appropriate to the session's
   modules, check `corpus/health`, then if unhealthy trigger `corpus/update`
   and poll `corpus/status/{job_id}`. Do not rely on the legacy module fallback.
8. Treat any unexpected disconnect mid-SSE as a failed run and re-submit.
9. For the appointment dossier: `GET …/dossier/chronology`, let the person
   confirm/correct entries and facts (`PUT`), then `POST …/dossier` (JSON or
   PDF). Show `deadlines` first and never hide `provisional`/`missing_input`.
10. Plain language (core 3.4.0): before the ack, show
    `GET /meta/disclaimer/plain` (and `GET /meta/privacy`) in the person's
    language; send `plain_languages` with `/analyze`; for a stored case use
    `GET /cases/{case_id}/plain` and render `banner` first; set the HTML
    `lang` from `bcp47`.

---

*Generated for Citizen v2.0.0 (D-024/D-025 refactor). Guard test
`tests/unit/test_api_documentation.py` keeps this catalog in sync with the
live OpenAPI schema.*

### WP-131 tenancy implementation (core 3.6.0)

Approved/supported `mietrecht` 0.2.1 (D-082) exposes its intake schema, drafts and source scope
through the existing module endpoints. Source types `betrkv`, `heizkostenv`
and `landes_mietrecht` extend the corpus catalog. State sources have
`has_scraper: false`; explicit source-checked normalized snapshots are supported
by the existing corpus service. Source excerpts and readiness counts do not
establish complete state/municipality coverage. Module coverage records make
unsupported areas explicit; calculators never assume a designation or default
ceiling from missing records. No API route or SSE event is removed/renamed.
The current disclaimer acknowledgement is `v3.12.0`.


### WP-132 employment implementation (core 3.7.0 / module API 3.5)

Experimental `arbeitsrecht` 0.2.0 exposes its public intake schema, three deadline
specs, five qualified calculator modes, guarded drafts and employee-side dossier.
Chronology `facts` add optional `kenntnis_datum` (ISO date): explicitly confirmed
knowledge of the termination date. It is distinct from `zugang_tatsaechlich`
(receipt), `ereignis_datum` (termination) and the letter date. Missing knowledge
never borrows another date. Module specs can now execute the `kenntnis` trigger.
Existing receipt/event/service/administrative semantics and error envelopes remain.

The §4 KSchG rule is `critical` and stays visible with `missing_input` when
receipt, calendar or qualifications are unconfirmed. Small employers and short
service do not suppress this warning. Required administrative consent needs
separate assessment. Jobseeker-registration dates are preliminary planning aids:
no automatic decision about lateness, agency hindrances, benefits or Sperrzeit.
The long branch requires confirmation of a working-day reporting target; otherwise
no date is emitted rather than omitting a legally required end rollover.

Corpus types `tzbfg`, `entgfg`, `milog`, `muschg`, `arbzg` and `arbgg` extend the
existing catalog and PostgreSQL constraint (migration 018). Existing `kschg` and
`burlg` now support official federal ingestion. None is selected automatically.
Apply migrations before explicitly selecting and ingesting deployment corpora;
implementation fixtures and source checks do not establish deployment readiness.
Disclaimer acknowledgement is `v3.12.0`; prompt set is `3.5.0`. Owner evaluation and promotion completed under D-082.


### WP-133 contract implementation (core 3.8.0 / module API 3.6)

Experimental `vertragsrecht` 0.2.0 exposes its public intake schema, four
qualified date rules, guarded withdrawal/defect/termination/passenger drafts,
and consumer-side dossier through the existing module endpoints. Source keys
`egbgb` and `eu261` extend the existing catalog and PostgreSQL constraint
(migration 019). No HTTP route, error envelope or SSE event is replaced.
Sources still require explicit operator selection and ingestion.

The `vr_vermutung` date marks a qualified ordinary-goods evidence-presumption
period under §477 BGB; **it is not a filing deadline**. It has no §193 rollover.
Other rules require explicitly confirmed regime, event and exception facts;
regular limitation requires a manually confirmed relevant 31 December after
both accrual and knowledge conditions are met. Unconfirmed facts produce
`missing_input`, never a guessed date from the invoice or letter.

Calculator modes are `default_interest`, `withdrawal`, `flight_compensation`.
The public intake schema lists their facts and qualified confirmations.
Results remain provisional; parameters are owner-approved (D-082). Interest uses bounded
dated base-rate segments and exact intermediate arithmetic. Flight distance
alone does not establish entitlement or a lawful reduction. Withdrawal outer
limits, late notice, service-performance extinguishment and special regimes
need explicit qualification; unsupported cases remain unavailable/review items.

EUR-Lex ingestion preserves article identity and official provenance, and
rejects empty/challenge/incomplete content. Offline parser fixtures and source
inspection do not establish successful deployment ingestion, live inference
quality. Owner evaluation and promotion completed under D-082.
Current disclaimer acknowledgement is `v3.12.0`; prompt set is `3.12.0`.



### WP-134 traffic implementation (core 3.9.0 / module API 3.7)

`verkehrsrecht` 0.1.1 is an approved/supported peer module (D-082), requiring explicit
selection. Public module detail exposes its intake schema, document types,
versioned parameters and owner-reviewed static copy through existing endpoints.
No route, error envelope or SSE event is replaced. HTTP fact envelopes stay
additive and unchanged.

The critical `vk_einspruch` rule requires `document_type: bussgeldbescheid`,
`zustellung_tatsaechlich`, `zustellungsart: inland`, `bundesland`,
`feiertagskalender_bestaetigt: true`, confirmed additional local holidays in
`feiertage_zusaetzlich`, and the four declared `qualifikationen`:
`bussgeldbescheid_bestaetigt`, `zustellung_wirksam_bestaetigt`,
`regulaerer_einspruch_bestaetigt`, `kein_sonderregime`.
All must be true. The service day is excluded from the 14-day objection
period; `stpo_43` applies the current statewide and confirmed local calendar.
Missing facts produce `missing_input`; another document type produces
`not_applicable`. No letter/hearing date fallback or automatic longer period
for missing instructions. A file-access request does not stop the objection
period. Court/foreign/public-service cases need separate review.

Calculator modes: `sanction_lookup`, `prosecution_limitation`,
`driving_ban_start`, `register_retention`. The public intake schema documents
all typed facts/confirmations. Proposed parameters cover only the bounded
2026-11-27 to 2026-12-31 snapshot. Historical/transitional cases, unknown
qualifications and unsupported regimes produce `unavailable`; supported
results remain `provisional`. The sanction table covers BKat no.11.3 speed
bands only, with confirmed tolerance, vehicle class, location and ordinary
negligence without aggravation/repeat-offender rules. Limitation returns a
mathematical boundary under the current six-month standard regime, never a
finding of expiry. Ban timing uses `latest_effective_date` (never `expiry_date`) with an explicitly
labelled summary, and separates it from actual
custody/endorsement duration start. Register results give individual periods
and an unadjusted input sum, never a legally effective score or permission
to drive. Tilgung and deletion remain distinct: `overlap_end_date` is inclusive,
`deletion_earliest_date` is the following day. §33(1) no.1 interruptions
are accepted at most once.

Corpus additions `owig`, `stvg`, `stvo`, `bkatv`, `fev`, `stpo` use the
existing federal adapter and source identity/provenance (migration 020).
**Coverage is partial:** the paragraph scraper omits annexes/tables, including
BKat and point tables. Source descriptions expose that limitation; selected
annex rules are versioned parameters, not a complete ingested corpus.
Exact paragraph lookup matches hierarchy segments, so §1 cannot boost §10.
No deployment ingestion, live inference or human promotion is established.

Current disclaimer acknowledgement is `v3.12.0`; prompt set is `3.12.0`.

### WP-135 family implementation (core 3.10.0 / module API 3.8)

`familienrecht` 0.3.1 is an approved/supported peer module (D-082). Existing REST/MCP
module-detail surfaces expose its intake schema, source scope, calculators,
drafts and plain copy. No new endpoint or module-selection default is added.

The `fam_beschwerde` rule computes one calendar month only for
`document_type=famfg_regulaerer_endbeschluss`, confirmed domestic formal
written notification in `zustellung_tatsaechlich`, and all qualifications:
`regulaerer_endbeschluss_bestaetigt`, `zustellung_wirksam_bestaetigt`,
`kein_113_verfahren_bestaetigt`, `kein_sonderregime`. Confirm `bundesland`,
`feiertagskalender_bestaetigt` and any `feiertage_zusaetzlich`.
`famfg_16` uses §16 Abs.2 FamFG/§222 ZPO and the current civil calendar.
No issue-date fiction or automatic substitute year is used. Informal/failed
notification, §113 matrimonial/contentious family matters, urgent decisions,
transaction approvals and other special regimes are outside this rule;
`not_applicable` or `missing_input` is not a finding that no deadline exists.
§§57,63 Abs.2–3,114,117 FamFG need prompt individual review as appropriate.

The existing calculator projection exposes `family_checks`, with
`minimum_maintenance`, `uvg_amount`, `retroactive_maintenance` or `none`.
All calculated values remain `provisional` with `review_status=proposed`.
Unknown facts/regimes or missing parameter coverage yield `unavailable` and
`deterministic_result=null`; no fallback parameters or entitlement findings.
`as_of` selects the bounded 2026 `maintenance_rules` parameter row.

Amount checks require `period_month=YYYY-MM-01`, `age_at_month_end` for that
month, explicit applicability/current-regime/age/minority/full-benefit
confirmations and calculation-specific qualifications in the intake schema.
No child name or birth date is needed. `minimum_maintenance` returns
`minimum_cents`, `child_benefit_credit_cents` and `amount_cents` only for
the qualified statutory 100% minimum/one-parent-care regime. UVG uses the
full credit plus `maintenance_received_cents` and `orphan_received_cents`
from the same month, floored at zero. It additionally requires complete
eligibility/income qualifications, stable age band/full-month eligibility,
no §2 Abs.4 deductions, and §1 Abs.1a confirmation for ages12–17. Partial
months, unsupported income deductions and in-month UVG age transitions refuse.
These are arithmetic checks, not awards or eligibility decisions.

`retroactive_maintenance` returns only `conditional_start_date` from a
qualified `event_on` and `event_basis=information_request|default|lis_pendens`.
The minor-child regime, legal effectiveness, claim existing at month start
and absence of special retroactivity must be confirmed. It is not a filing
or limitation deadline. Other maintenance regimes require separate review.

Corpus additions `famfg`, `uvg` (canonical citation `UhVorschG`, alias `UVG`)
and `minuhv` (`MinUhV`) use the existing federal parser, citation mappings and
migration 021. All remain unchecked by default. Real source snapshots were
parsed offline; this does not establish deployed corpus population.
No Düsseldorfer Tabelle, income-group or self-retention data is bundled
(OQ-7); spousal/shared-care/adult-child awards remain outside calculation scope.

Drafts `pruefhinweise`, `auskunft`, `stellungnahme`, `uvg_vorbereitung` retain
`[BITTE PRÜFEN]`, meet no deadline and send nothing automatically. Custody,
contact and child welfare remain referral-first; minimise third-party data.
Current disclaimer acknowledgement is `v3.12.0`; prompt set is `3.12.0`.
Owner evaluation and promotion completed (D-082); live-inference measurements remain separate.

### WP-136 residence/asylum preparation (core 3.11.0 / module API 3.9)

Experimental peer `aufenthaltsrecht` 0.1.0 requires explicit request/session
selection; deployment enablement never selects it. The existing module detail
and plain-copy endpoints expose its intake schema, templates and language list.
No endpoint, envelope, error or SSE event is replaced.

Eight critical rules use existing confirmed domestic service/event facts and
`vwgo_57` rollover (§57 Abs.2 VwGO/§222 ZPO), including confirmed local holidays:

| Spec | `document_type` | Duration | Additional `qualifikationen` |
|---|---|---|---|
| `auf_klage` | `auslaender_widerspruchsbescheid` | 1 month | `vorverfahren_abgeschlossen_bestaetigt` |
| `auf_direktklage` | `auslaender_direktklage` | 1 month | `direktklage_land_bestaetigt` |
| `auf_widerspruch` | `auslaender_widerspruch` | 1 month | `widerspruch_land_bestaetigt` |
| `asyl_klage` | `asyl_zwei_wochen` | 14 days | `asyl_neues_recht_bestaetigt`, `zweiwochenfrist_bestaetigt` |
| `asyl_36_klage` | `asyl_36` | 7 days | `asyl_neues_recht_bestaetigt`, `wochenklage_bestaetigt`, `eilrechtsschutz_36_bestaetigt` |
| `asyl_36_eil` | `asyl_36` | 7 days | `asyl_neues_recht_bestaetigt`, `eilrechtsschutz_36_bestaetigt` |
| `asyl_34a_klage` | `asyl_34a` | 7 days | `asyl_neues_recht_bestaetigt`, `wochenklage_bestaetigt`, `eilrechtsschutz_34a_bestaetigt` |
| `asyl_34a_eil` | `asyl_34a` | 7 days | `asyl_neues_recht_bestaetigt`, `eilrechtsschutz_34a_bestaetigt` |

Every rule requires `rbb_richtig_bestaetigt`, `aktuelles_regime_bestaetigt`,
`kein_sonderregime`. Lawsuit/objection rules also require
`wirksame_zustellung_bestaetigt`. Interim applications instead require
`wirksame_bekanntgabe_bestaetigt`, `inlaendische_bekanntgabe_bestaetigt` and
use `ereignis_datum` for independently confirmed effective notification;
`zustellungsart=inland` remains required. A later lawsuit service date must
never replace that notification date.
These are qualified confirmations, never model-inferred booleans. Missing facts
return `missing_input` without a definitive date; unmatched documents return
`not_applicable`. Critical multilingual action text retains urgent referral in
both cases. Klage and Eilantrag are separate items, not substitutes.

Current §36 AsylG interim relief is in **Abs.2**, and §34a in **Abs.3** as
verified 2026-11-27. §87e/EU transition, old-law, airport/border and unidentified
regimes require individual review. No generic annual replacement period is
applied to defective asylum notices. State-law objection availability is not
automatically resolved: all states require concrete dated evidence and
qualification. Letter dates never replace actual confirmed service.

`residence_checks` accepts `title_expiry`, `residence_period`,
`livelihood_budget` or `none`. The public intake schema specifies exact input
and qualification keys. `residence_rules` is owner-approved (D-082), valid 2026-11-27 through
2026-12-31. Results are `provisional` or `unavailable`, never eligibility or
status decisions. Title checks compare proven receipt with expiry (including
the last valid day); future receipt, late applications and Schengen visas
require review. Residence arithmetic returns the five-year anniversary only
for confirmed uninterrupted lawful ordinary residence. Budget arithmetic uses
whole cents with insurance entered separately from other need; no guessed
threshold or implicit Sozialrecht load. `budget_balance_cents` may be negative.

Templates: `pruefhinweise`, `verlaengerung`, `akteneinsicht`, `fristbitte`.
All retain `[BITTE PRÜFEN]` and draft/provenance markers; no asylum narrative or
automatic filing. `fristbitte` is limited to confirmed extendable authority
periods, never statutory lawsuit/interim-application periods.

Corpus additions: `aufenthg`, `asylg`, `aufenthv`, `beschv`, `freizuegg_eu`,
`stag`, `vwgo`, via existing federal adapter and migration 022. No deployment
population or complete annex/state/EU coverage is claimed.

The module supplies `de`, `de-LS`, `en`, `ar`, `fa`, `uk`, `tr`, `ru` copy.
Core disclaimer/AI/privacy endpoints additionally accept `ar,fa,uk,tr,ru` through
their existing `lang` parameter. Additional-language dates use ISO `YYYY-MM-DD`;
`bcp47` matches the language key and `register` is `plain`. Module copy has
`review_status=reviewed`; core summaries retain `review_status=draft`. No implicit translation/fallback or GUI/RTL acceptance.
The deterministic sentence/duty-of-care checks include these scripts and
selected discouraging phrases; they do not replace fluent human review.

Current disclaimer acknowledgement is `v3.12.0`; prompt set is `3.12.0`.

The approved WP-136 safety supplement adds optional `excludes_confirmed` to
module deadline specs. A true excluded fact rejects direct evaluation; dossier
results are `missing_input` without a date. M7 declares incompatible two-week,
one-week and interim-procedure confirmations in this data, rather than choosing
the longer deadline from conflicting input.

Plain deadline-copy entries may opt into `referral_when_not_applicable: true`.
An opted-in critical not-applicable result exposes `referral_required: true`;
the existing `banner` module/spec pointer can select that item without inventing
a date. Missing-input and computed/provisional critical items retain priority.
Other modules' behavior is unchanged. M7 opts in to retain urgent referral for
unsupported procedures, including old-law, airport and unknown asylum cases.

In M7's LLM-driven calculator path, confirmations must come from one explicit
`CITIZEN_RESIDENCE_FACTS:` JSON object in the source, containing the allowlisted
calculator fields from its intake schema and `own_matter_confirmed: true`.
The module cross-check validates types and replaces the model's extracted dict
with these explicit source inputs. With no valid block, results are unavailable;
model-generated booleans never establish confirmation. Unknown/sensitive fields
are rejected and excluded from the extracted summary sent to explanation.
This introduces no endpoint; pure calculator calls still take explicit facts.

### WP-137 tax preparation (core 3.12.0 / module API 3.10)

The approved/supported `steuerrecht` module supports preparation of your own
income-tax matter. Existing REST/MCP module-detail `scope` adds optional
`third_party_assistance`: false for this module. Other modules may omit it.
This is supported-use metadata, not authenticated prevention of assistance
for others. Selection remains explicit; no module is a default.

The public intake schema supplies minimised calculator and procedural facts.
The `steuerrecht_einspruch` rule supports confirmed ordinary domestic postal
notification only, using `ao_122_2_inland` and `ao_108`. Explicit dispatch,
document type, domestic mode, instruction status, decision status, state,
holiday calendar and all declared qualifications are required. Missing dispatch
never falls back to issue date. Earlier actual receipt cannot shorten the
presumption; later/disputed/nonreceipt and special modes return no date with
referral. `qualifikationen` includes the positive confirmations and exclusion
flags declared in the module's public intake schema. No new HTTP endpoint,
SSE event or generic facts field is introduced.

`tax_checks` supplies parameter-backed provisional 2026 tariff, capped allowance,
same-basis assessment-difference and ordinary mandatory unadvised filing checks.
The filing date is narrowly precomputed as 2027-08-02 and requires explicit
calendar/current-regime and no-special-case confirmations; it is not a payment
deadline. Unsupported years and missing parameters return unavailable. The
LLM path needs a single strict `CITIZEN_TAX_FACTS:` JSON object; model assertions
alone do not establish confirmations. See the module README coverage table.

Draft types are `einspruch`, `aussetzung`, `aenderung`; unconfirmed assertions
retain `[BITTE PRÜFEN]`. An objection/request alone does not suspend collection
or replace another remedy. Static copy is DE/EN/de-LS, review status `reviewed` (D-082).
`estg`, `ao`, `solzg`, `fgo`, `stberg` are supported corpus types through guarded
migration 023; parser tests do not establish deployment source population.
Human review, promotion, live quality and GUI acceptance remain unverified.

### WP-138 inheritance preparation (core 3.13.0 / module API 3.11)

`erbrecht` is approved/supported (D-082) and retains `schenkungsrecht` as a legacy alias.
Explicit selection is required; no module is preselected. Existing module-detail
responses expose the confirmed-facts intake schema, dossier content and guarded
preparation drafts through the existing contracts. No endpoint is added.

The existing deadline library now implements `bgb_193` using the civil/state
holiday calendar and explicitly confirmed local holidays. Inheritance rules use
separately confirmed knowledge dates: ordinary six-week or qualified six-month
Ausschlagung (§1944 BGB), and qualified three-month acquisition notification
(§30 ErbStG). Document/death dates do not establish those triggers. Unsupported,
contested, suspended, minor/incapacity and special regimes require individual
review without a definitive date. Ordinary compulsory-share limitation and
claims against donees (§2332 BGB) remain separate, information-only checks.

The module's `inheritance_checks` calculator consumes only an explicit strict
`CITIZEN_INHERITANCE_FACTS:` JSON block from source text for pipeline cross-checks.
Model assertions cannot establish confirmations. It provides bounded 2026
statutory-share checks for living children without representation, with no spouse
or a confirmed supported marital regime; conditional compulsory-share arithmetic;
and bounded ErbStG allowance/class/rate arithmetic. Unsupported succession,
foreign/special assets, unresolved valuation, prior gifts or tax exceptions
produce unavailable results rather than default assumptions. This is not a
complete estate valuation, entitlement decision or tax assessment.

Drafts cover a compulsory-share information request and a disclaimer preparation
sheet. They retain `[BITTE PRÜFEN]`, are never sent automatically and establish
neither a will nor an effective disclaimer. Court/notarial form, authority and
timely effective receipt require individual verification; an information request
does not by itself suspend limitation. Minimise third-party and financial data.

ErbStG/HöfeO publisher identities and HöfeO retrieval names are corrected while
retaining stored keys; module inheritance scope includes already-supported
FamFG. No database migration, deployed corpus population or live inference is
part of this change. Parameters and static DE/EN/de-LS copy are owner-approved under D-082. See D-080 and the module README for
precise coverage and verification. Disclaimer acknowledgement is `v3.12.0`;
prompt set is `3.12.0`.


### WP-139 criminal preparation (core 3.14.0 / module API 3.12)

`strafrecht` 0.3.1 is approved/supported (D-082), own-matter and referral-first for accused
and injured persons. Explicit selection is required. Supported qualified
critical dates: penal-order objection (§410 StPO), appeal/revision with separate
confirmed pronouncement/presence or effective service (§§314/341), and the separate
§172(1) complaint and §172(2) judicial-application clocks. The latter requires
confirmed admissibility and no statutory exclusion; preparing the actual
application remains for legal assistance. Youth, foreign/special regimes, disputed triggers and missing confirmations
produce referral without a definitive date. The local StPO §43 calendar is reused.
§40 arithmetic is a conditional 2026 daily-rate comparison from confirmed net
income and period days; it is neither sentencing nor a living-needs assessment.
Limitation remains information-only. Drafts contain no merits or statement on
an accusation; defence appointment is only prepared, not promised. Unconfirmed
material retains `[BITTE PRÜFEN]`. Module static copy/parameters are owner-approved (D-082).

The manifest declares `inference_policy: local-only`. Any mixed selection inherits
this restriction. Before case-derived retrieval/embeddings or inference, and at
every outbound attempt, an enabled on-prem profile and loopback chat **and**
embedding destinations are required. There is no external fallback or consent
override; a configured but disabled local profile remains disabled. With local
inference unavailable, analysis retains normalization and deterministic
preparation in existing SSE envelopes: the existing `module_selection` event
has `status: required` and payload error `INFERENCE_POLICY_REQUIRED`; terminal
output explains local-only processing and referral. Conversation/case-chat done
events retain `selection_required: true` and disclosure/provenance with explanatory
`full_response`. Re-evaluation returns `INFERENCE_POLICY_REQUIRED` and detail.

Persisted conversation history lacks authoritative module scope. Both conversation
inference entry points therefore require local inference even when a later
message selects another module. This prevents export of retained restricted
content through a changed selection. Explicitly scoped new analyses and saved-case
chat use their explicit/recorded scope. Preselection intake and preset suggestions
also lack trustworthy scope: without suitable local inference they use existing
deterministic fallbacks. Unscoped ingestion always retains local extraction/OCR;
AI OCR synthesis is suppressed when local inference is unavailable. No new
history storage, consent field or endpoint is introduced. These are technical
egress restrictions, not a lawful-basis determination under Art. 10 GDPR.

StGB (`stgb`), JGG (`jgg`) and SGB XIV (`sgb14`) join the existing federal-statute
catalog and PostgreSQL source constraint via migration 024; StPO and OWiG are
reused. Sources remain explicitly selected; implementation does not ingest a
deployment corpus. Dated primary-source evidence is in the module's `sources/`.
Owner evaluation and promotion completed (D-082); live-inference measurements remain separate.
Current acknowledgement is `v3.12.0`, prompt set `3.12.0`; see D-081.

### Module approval status (D-082, 2026-11-28)

All eleven legal-area modules are owner-approved/supported and return `tier: verified` through the existing catalog contract. `andere` is approved for routing only and still returns `tier: experimental`. No new status field is introduced. Provider-mode eligibility follows the existing tier policy; `ENABLED_MODULES` overrides it. Session scope remains explicit, and Strafrecht remains local-only. Current acknowledgement: `v3.12.0`.
