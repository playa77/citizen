# D-082 — Owner evaluation and module approval

- **Date:** 2026-11-28
- **Status:** Accepted: owner reports evaluating all modules and requests approved/supported status.
- **Reversibility:** Reversible metadata promotion; no publication or deployment authorized.
- **Supersedes:** D-071 deferred human-review status for the installed modules; pre-approval status statements in D-072–D-081 and their implementation plans remain historical.

## Context and authority

After WP-139 merged (origin/main `5c5ae8b`), the owner stated: “i have evaluated all moduls” and requested that all module statuses become approved/supported and documentation reflect this. The owner confirmed that `andere` is approved only for its existing routing scope and retains its technical tier.

## Decision and consequences

All eleven legal-area modules are approved and supported within their existing documented boundaries, represented by the existing `verified` tier. Their parameter review status is `verified` and static plain-language copy is `reviewed`, on the basis of the owner's evaluation. Patch module versions record this metadata change. Generated case-specific documents remain drafts with human-confirmation requirements. Per-calculation `proposed`/`provisional` statuses and individual-case legal-review requirements are distinct from module/parameter approval and remain unchanged.

`andere` is approved/supported as a routing-only catch-all. It retains `experimental` because it has no legal engines or goldset. No artificial goldset or engine is introduced to satisfy promotion criteria.

Under the existing D-037 policy, all eleven verified legal-area modules become eligible by default in provider mode. Explicit `ENABLED_MODULES` still overrides eligibility; neither tier nor deployment enablement selects a user's session. Strafrecht remains local-only, including mixed scopes; own-matter, privacy and special-regime restrictions remain unchanged.

This records the owner's evaluation, not an agent-run live evaluation or a newly published live report. The owner directs promotion on that evidence; this is the specific acceptance basis for the current set alongside existing synthetic reports, rather than a claim that the generic published pipeline-report gate was rerun. Future module promotions retain the ordinary authoring gates. No professional reviewer identity, certification, complete corpus ingestion, GUI/RTL acceptance, Art. 10 lawful basis, or release/deployment approval is inferred. Open technical and legal limitations remain open.

## Alternatives and verification

Keeping the implemented modules experimental would contradict the requested approval. Adding a new approved/supported tier would change the registry architecture unnecessarily. Existing tiers express the requested state without a schema or resolver change.

Verify manifest/schema validity, offline dossier/plain gates, provider eligibility and unchanged empty-session/local-only behavior. The canonical DE/EN notices and acknowledgement version are updated together; existing historical reports are retained as evidence for their original versions.

## Verification record — 2026-11-28

Verified locally on `codex/module-approval`, based on merged `origin/main`
`5c5ae8b`, using the existing Python 3.12 virtual environment:

- All 12 module manifests validated; only the existing routing-only `andere`
  warnings remain (no goldset, addendum or errata file).
- All 22 deterministic dossier/plain evaluation gates passed. Reports for the
  new module versions are stored under each module's `goldset/reports/`.
  These are offline reports, not live pipeline measurements; core summaries
  retain their separate draft review status.
- Unit/integration suites: 2,429 passed, four skipped, 25 warnings, using
  disposable PostgreSQL 16/pgvector. Warnings include existing asynchronous
  cancellation/dependency warnings; no live-inference evaluation was run.
- Offline module/session regressions: 23 passed.
- Final API documentation, disclaimer/addendum and module-content checks:
  72 passed after the final documentation edits.
- Ruff lint and format, mypy with `--python-version 3.12`, purpose-drift and
  Git whitespace checks passed. Plain mypy's configured Python 3.11 target
  cannot parse the installed Python 3.12 NumPy stubs; the documented CI
  Python 3.12 invocation passed. Python 3.11 was not tested locally.

This implementation verification record precedes PR publication. No deployment
or change to the separately owned GUI was performed. The pre-existing local
`AGENTS.md` edit is excluded from the module-approval changes.
