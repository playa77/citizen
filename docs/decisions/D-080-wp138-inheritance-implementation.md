# D-080 — WP-138 experimental Erbrecht backend

- Date: 2026-11-28
- Status: Experimental backend implemented; final verification recorded below. Human review/promotion deferred.
- Authority: Owner approved the [specific proposal](../superpowers/plans/2026-11-28-wp138-proposal.md): “approved. proceed.”
- Reversibility: Additive module content and existing calendar/source repairs.
- Execution: [plan and results](../superpowers/plans/2026-11-28-wp138-implementation.md).

## Context and decision

Extend experimental erbrecht through existing module SDK interfaces, retaining
schenkungsrecht as its legacy alias. Implement the already-declared bgb_193
rollover with the existing civil/state calendar and confirmed local holidays.
Reuse confirmed knowledge/event and qualification facts, not death/document-date
fallbacks. Correct verified ErbStG/HöfeO publisher identities and HöfeO retrieval
mapping while retaining stored keys; include already-supported FamFG in module
scope. No new source type, migration, service or endpoint is approved.
The historical HöfeV retrieval spelling is retained alongside canonical HöfeO.
Automatic draft selection uses a neutral preparation sheet: the existing selector
cannot distinguish subject matter from a generic month/day deadline. The two
subject-specific sheets remain available for deliberate selection; no selector
contract is changed.

## Rationale and alternatives

The existing calendar and source adapters provide deterministic dates and
primary-law evidence without a parallel inheritance engine. Information-only
warnings avoid shared edits but leave the advertised calendar entry unavailable.
A separate inheritance service adds infrastructure without demonstrated need.

## Consequences and limits

Domestic statutory succession and tax arithmetic are bounded to documented,
confirmed inputs. Unsupported foreign/special regimes, disputed triggers and
suspension/restart require referral without definitive results. Drafts prepare
appointments or requests; they neither create a will nor constitute formally
effective disclaimer declarations. Parameters remain proposed, copy draft and
maturity experimental under D-071. No deployment ingestion, live inference,
GUI, dependencies, commit, push or publication is authorized.

## Verification

Core 3.13.0 / module API 3.11; erbrecht 0.3.0; disclaimer 3.10.0,
prompt set 3.11.0. Full project suite: **2,363 passed, four existing skips** on
disposable PostgreSQL 16/pgvector through migration 023. Additional threshold-
relief regression: focused calculator suite **34/34**. Ruff lint/format,
Python-3.12-target mypy (113 files), all twelve module validators and purpose
checks pass. Dossier **19/19** with actual guarded neutral annex, all metrics
1.0; plain **16/16**. Reports retained in module goldset/reports.

Independent review identified synthetic-case anchor/facts defects; root
reproduced eight failures, corrected them and verified the intended amounts
and refusal reasons. The reviewer hit an account limit before a final verdict;
independent review remains incomplete. Root completed author review. Existing
NumPy/default-target typing limitation, four skips, deprecations and asynchronous
teardown warnings are detailed in the execution record. No live quality,
deployment population or human-review claim.

Work remains uncommitted/unpushed on codex/wp-138-erbrecht at base 05e7ca4.
Owner AGENTS.md edit preserved. Historical top-level CHANGELOG/DECISIONS/
ARCHITECTURE files remain absent; module changelog, this decision and the
roadmap/execution record provide scoped release traceability.

## Pull-request publication authorization

The owner subsequently requested: “prepare and open a pr with this session's
work.” This authorizes committing the verified WP-138 changes on
`codex/wp-138-erbrecht`, pushing that branch and opening a PR against `main`.
The pre-existing owner edit to AGENTS.md remains outside the commit and PR.
This supersedes the earlier implementation-only no-commit/no-push boundary for
these actions. Merge, release, deployment, live inference and verified promotion
remain outside scope. Remote main was refreshed and still matched base 05e7ca4
when preparing publication; earlier handoff statements remain historical.
