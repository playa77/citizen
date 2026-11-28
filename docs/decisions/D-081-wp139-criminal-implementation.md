# D-081 — WP-139 experimental Strafrecht backend

- Date: 2026-11-28
- Status: Experimental backend implemented and automatically verified; human review/promotion pending.
- Authority: Owner approved the [specific proposal](../superpowers/plans/2026-11-28-wp139-proposal.md): “approved. proceed.”
- Reversibility: Additive module content, egress restriction and source migration.
- Execution: [plan and results](../superpowers/plans/2026-11-28-wp139-implementation.md).

## Context and decision

Implement own-matter accused/injured preparation using existing module interfaces.
Declare local-only inference on the module; mixed scope inherits the restriction.
Enforce before case-derived traffic and at outbound chat/embedding guards. Require
an enabled on-prem profile and loopback chat/embedding destinations, with no
consent override or remote fallback. Leave the local profile disabled. If local
inference is unavailable, retain deterministic preparation and referral. Audit
unscoped document paths and fail closed rather than exporting unknown material.
Conversation history has no persisted authoritative module scope, so both
conversation inference entry points are local-only even if a later message
selects a different module. This prevents laundering retained criminal content
through a peer-module selection. Unscoped OCR synthesis, intake and preset
suggestions also require local inference; their local extraction/keyword
fallbacks remain available. No new history/scope storage is introduced.
Extend existing federal source adapters/catalog and the single migration chain
with StGB, JGG and SGB XIV; reuse StPO and OWiG.

## Rationale and alternatives

Local-only permits future local analysis while preventing the new profile from
exposing criminal-case content. Deterministic-only omits local analysis; an
external-consent design requires new consent/storage contracts and unresolved
legal review. Neither alternative is included. The technical policy establishes
no lawful basis under Art. 10 GDPR and is no substitute for that review.

## Consequences and limits

Default installations offer deterministic Strafrecht preparation until a suitable
local runtime is separately configured/enabled. Qualified deadlines, conditional
§40 arithmetic and guarded drafts require confirmed facts. Limitation is
information-only. Unsupported youth/special regimes and disputed triggers refer
without definitive dates/results. Human review/promotion deferred under D-071;
module experimental, parameters proposed, copy draft. No law-enforcement use,
defence strategy, deployment ingestion, live inference, commit, push or release.

## Verification

Core 3.14.0/module API 3.12; Strafrecht 0.3.0; disclaimer v3.11.0;
prompt set 3.12.0. Final full suite: **2451 passed, 4 existing skips** on a
disposable PostgreSQL 16/pgvector database through the sole head 024. Ruff
lint/format and Python3.12-target mypy pass (114 application files), all 12 module
validators pass, purpose-drift and diff-whitespace checks pass. Policy suite 20/20
includes mixed scope, remote single/batch embeddings, chat/fallback/streaming,
nested/child contexts, retained-history downgrade, OCR/intake and immediate
source closure under restricted context. Rule/source checks 49; content 20.

Deterministic dossier 20/20 (actual guarded draft annex, all metrics1.0) and
plain 17/17 pass. Final reports are retained in
`modules/strafrecht/goldset/reports/`. Twenty-three official source resources
were inspected with dated URLs/hashes and bounded request/retry records under
`sources/`; this does not establish corpus population or live analysis quality.
Fresh independent review identified the now-fixed conversation scope downgrade;
whole-change review found no further Important/Critical issues. Author follow-up
reproduced/fixed delayed wrapper cleanup with a RED→GREEN regression and repeated
the full suite. Version-comment polish findings are fixed; none deferred.

Default-target `mypy app/` still fails in installed NumPy stubs using a Python3.12
`type` statement with a configured 3.11 target; the CI-supported 3.12 target passes.
Four existing skips: removed CORS_ORIGINS setting, unfinished GET-intake error
path and two spaCy controls without de_core_news_lg. Existing pytest-asyncio,
testcontainers/bs4 deprecations and asyncpg connection-cancellation warnings
remain (25 warnings in final run). No system/runtime workaround, model install,
live inference or human/legal/language promotion is claimed.

Work is uncommitted/unpushed on `codex/wp-139-strafrecht`, based on the refreshed
WP-138 merge `fb833ec`. The owner's pre-existing AGENTS.md edit is preserved.
No commit, push, deployment, release, live test or local-profile enablement was
authorized or performed. Historical deleted top-level decision/changelog files
remain absent; this record, the module changelog and linked execution record
provide scoped traceability.


## Pull-request publication authorization

The owner subsequently requested: “prepare and open a pr with this session's
work.” This authorizes committing the verified WP-139 changes on
`codex/wp-139-strafrecht`, pushing that branch and opening a PR against `main`.
The pre-existing owner edit to AGENTS.md remains outside the commit and PR.
This supersedes the implementation-only no-commit/no-push boundary for these
actions. Merge, release, deployment, local-runtime enablement and live inference
remain outside scope. Origin was refreshed for publication and main still
matched base `fb833ec`; earlier uncommitted/unpushed statements are historical.
