# WP-139 Implementation Plan

> Execute with superpowers:executing-plans, test-driven-development and
> dispatching-parallel-agents for disjoint rule/source and content work.

**Goal:** Experimental Strafrecht backend through WP-139.1–.9.
**Architecture:** Existing module SDK/calendar/content adapters plus the approved
module local-inference restriction and federal source types. No new service.
**Tech Stack:** Python/FastAPI, YAML, Decimal, PostgreSQL 16/pgvector.
**Spec:** [approved proposal](2026-11-28-wp139-proposal.md).

## Global constraints

Owner approved proposal and proceeding on 2026-11-28. Use dedicated branch
codex/wp-139-strafrecht and existing environment; preserve AGENTS.md. No commit,
push, deployment ingestion, dependencies, live inference or verified promotion.
Parameters proposed, copy draft, maturity experimental. No local-runtime enablement.

## Review focus

- Mixed-module requests inherit the strongest restriction, regardless of order.
- Streaming/task boundaries, retries and embedding paths cannot lose policy.
- Unscoped document ingestion cannot silently export criminal-case documents.
- Appeal triggers distinguish pronouncement/presence from service; §172 stages
  differ; unsupported or unconfirmed facts never acquire dates by fallback.
- §40 arithmetic cannot imply a judicial sentence or a limitation expiry.

### Task 1: Local-only policy (root)

Files: app/modules/{manifest.schema.json,registry.py}, app/services/inference_policy.py,
app/core/router.py, request/pipeline/chat/ingestion entry points and policy tests.
Interface: manifest inference_policy='local-only' (default unrestricted);
context manager inference_scope(legal_areas); validate before case-derived traffic
and again at every outbound call, requiring enabled on-prem + loopback URLs.
- [x] Write/run failing remote, mixed, nested/task, fallback and embedding tests.
- [x] Implement declarative restriction with context-local monotonic scope and
  fail-closed unscoped document handling; preserve existing response envelopes.
- [x] Run focused policy/router/analysis/chat/ingestion regressions.

### Task 2: Verified sources, dates and calculations (rule worker)

Files: module fristen/calculators/parameters/sources, source catalog/retrieval/model,
migration 024, rule/source unit and integration tests.
Interfaces: existing SDK Calculator, CITIZEN_CRIMINAL_FACTS block; coordinate exact
IDs and qualification facts with content worker before fixtures are written.
- [x] Verify primary sources (one publisher request in flight, >=2s spacing,
  <=3 attempts/resource, <=10min publisher budget; no live inference).
- [x] Write/run failing qualified dates, literal §40 arithmetic/refusals and source tests.
- [x] Implement bounded module rules; limitation information-only; existing StPO
  calendar; additive StGB/JGG/SGB XIV migration and adapter entries.
- [x] Run focused checks and report exact supported/refused behavior.

### Task 3: Content, drafts and synthetic cases (content worker)

Files: remaining modules/strafrecht content, manifest 0.3.0/core_api>=3.12,
module content tests. No shared notices/version pins (root owns them).
Interfaces: existing templates/dossier/plain/goldset formats; Task 2 rule IDs.
- [x] Write/run failing scope/referral/draft/content behavior tests.
- [x] Add role-specific intake/dossier, form-only objection and defence preparation,
  referral-first source-bound profile, draft DE/EN/de-LS and >=15 synthetic cases.
- [x] Add actual rendered draft and literal positive/refusal goldset checks;
  run offline dossier/plain gates and retain reports after root versions are set.

### Task 4: Integration and verification (root)

Files: D-081, API/authoring docs, roadmap/catalog/TODO, notices, package/module API,
prompt/disclaimer versions and affected test pins.
- [x] Update notices and version pins consistently (core 3.14.0, module API 3.12,
  prompt set 3.12.0, disclaimer v3.11.0); record approval and limitations.
- [x] Run focused then full tests with disposable PG16/pgvector, lint/format,
  strict typing, module validators, purpose checks, deterministic reports.
- [x] Fresh independent whole-change review; fix important findings with tests.
- [x] Inspect Git state; report actual results, remaining limits and no commit/push.

## Execution ledger

Base fb833ec matches refreshed origin/main. Current checkout dedicated branch;
owner AGENTS.md edit preserved. Approval of proposal and 'proceed' supplies
execution authority without another approval round. Rule and content agents own
disjoint files; coordinate IDs, do not independently request same publisher.
Root owns shared privacy paths and version/notices integration. No commits.

### Implementation and review history

- Root implemented declarative `inference_policy: local-only`, preflight and
  per-send enforcement, monotonic context binding and per-resume stream scope.
  Initial policy RED: 12 expected failures; focused policy GREEN: 18, extended
  with retained-history downgrade coverage. No live calls were made.
- Rule worker verified 23 official resources with one publisher request in
  flight and paced >=2s spacing; added StGB/JGG/SGB XIV adapters and migration
  024. Rule/source checks: 49 passed. Calculator RED23, dates/source RED19 and
  referral-prefix RED3 were observed before their implementations/fixes.
- Content worker added 20 synthetic cases, all seven separately qualified
  clocks including §172(2), literal positive/refusal calculator expectations,
  role-minimised schema and guarded actual drafts. Content suite 20 passed.
  Real preset consumer exposed missing `name`; RED reproduced then fixed.
- Independent privacy review found conversation-history scope laundering:
  stored histories have no authoritative scope, so current selection cannot
  prove retained text belongs only to that module. Both conversation inference
  entry points now require local processing, without new storage architecture.
  Explicit analyses and saved-case chat retain explicit/recorded scope. Unknown
  preselection intake, suggestions and OCR synthesis are local-only too, with
  existing keyword/extraction/preparation fallbacks. This supporting behavior
  change is part of the approved fail-closed audit; D-081/API/notices record it.
- Whole-change independent review found no further Important/Critical defects.
  Minor version-comment fixes were applied; no deferred review findings remain.
- First full-suite attempt could not collect because module preset used `title`
  instead of consumed `name`; fixed with real-consumer regression. Next full
  run: 2414 passed, 38 failed,4 skipped. Diagnosed expected stub->implemented
  contracts, five invalid translated YAML scalars, missing disclaimer history,
  and AI-path tests requiring explicitly mocked local settings. No historical
  WP93 baseline bytes were refreshed: only new criminal source/preset additions
  are projected out, preserving every historical peer contract.
- Next run: 2445 passed, 5 failed,4 skipped. Turkish dotted-I sentence boundary
  caused readability failure; shortened to a plain sentence and the deterministic
  gate passed. Four mocked local-profile tests passed alone but failed after
  config tests rebuilt the lazy settings cache. Their fixture now binds the
  profile loader to that same current test settings object. No runtime profile
  is enabled or security check weakened for testing.
- Existing virtual environment reused; core metadata regenerated offline at
  3.14.0 without dependencies or network. Local profile remains disabled.
  No commits, pushes, live inference, deployment ingestion or human promotion.
- Ordered fixture regression: 120 passed, 2 existing skips. The next full suite
  passed 2450 tests with 4 existing skips. Investigating a prior teardown warning
  reproduced one new wrapper defect: closing the outer stream did not immediately
  close the inner source. A focused RED regression proved deferred cleanup and
  pending-generator destruction. The wrapper now explicitly uses `aclosing`;
  policy suite 20/20 GREEN, including immediate finalisation under the original
  restriction. Final full-suite repeat follows this application change.


### Final delivered verification

- Full suite after the stream cleanup fix: **2451 passed, 4 skipped, 25 warnings**
  in 95.02s; disposable PostgreSQL 16/pgvector migrated through024, one head.
- Ruff check/format: 114 app files; mypy with supported Python3.12 target: 114
  files, no errors. Default3.11-target mypy stops in installed NumPy stub syntax,
  matching the previously recorded environment limitation. No workaround applied.
- All12 module validators pass (proposed-parameter warnings intentionally remain).
  Purpose drift: 76 files/120 deny phrases, no hits. `git diff --check` passes.
- Dossier20/20 with actual guarded draft annex/all metrics1.0; plain 17/17 and
  core multilingual readability pass. Final reports 171320Z/171321Z retained in
  the module. Source verification 23 resources; deployment ingestion not run.
- Four existing skips: removed CORS config setting, unfinished GET-intake error
  path and two spaCy controls without the language model. Existing deprecation
  and asyncpg cancellation warnings remain; final run had no pending-wrapper
  destruction warning. No live quality, human review or verified promotion.
- Independent review complete; prior scope downgrade fixed. Author stream-close
  regression RED→GREEN and full suite repeated. Minor comment findings fixed,
  no deferred findings. No additional architecture beyond approved proposal.
- Final state: codex/wp-139-strafrecht at base fb833ec, all WP139 work uncommitted
  and unpushed. AGENTS.md owner edit preserved, no local profile enabled, no
  dependencies installed, no deployment/release or external publication.
