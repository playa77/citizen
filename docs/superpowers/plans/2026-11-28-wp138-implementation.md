# WP-138 Implementation Plan

> Execute the approved proposal task by task with test-first checks. Use
> superpowers:executing-plans and dispatching-parallel-agents for independent
> calculation and calendar/source work; integrate and review the delivered state.

**Goal:** Experimental Erbrecht backend, WP-138.1–.9, retaining schenkungsrecht.
**Architecture:** Existing module SDK, confirmed event facts, civil calendar,
source adapters, guarded drafts and static copy; no new contracts or migration.
**Tech Stack:** Python/FastAPI, YAML, Fraction/Decimal, PostgreSQL 16/pgvector.
**Spec:** [approved proposal](2026-11-28-wp138-proposal.md).

## Global constraints

Preserve AGENTS.md. No commits, push, publication, frontend, dependencies,
deployment ingestion or live inference. Review deferred under D-071;
parameters proposed, copy draft, maturity experimental. Owner approved the
specific bgb_193 rollover and inheritance source repairs; seek separate approval
for further material architecture changes. Existing dedicated branch is used.

## Review focus

- Death/document dates cannot replace separately confirmed knowledge triggers.
- Minor/incapacitated heirs, suspension, contested succession and foreign law
  yield referral rather than unconditional dates or shares.
- Tax checks must distinguish class/relationship, prior gifts, valuation,
  exemptions and threshold relief; unsupported inputs yield unavailable.
- An information request does not suspend limitation; preparation does not
  constitute a formally effective disclaimer or testament.
- Alias scope, statutory fractions, provenance and minimised intake stay intact.

### Task 1: Primary sources, qualified dates and source repairs

Files: app/fristen/rollover.py, app/services/{corpus,retrieval}.py,
modules/erbrecht/{fristen.yaml,sources/}, tests/unit/test_erbrecht_deadlines.py,
tests/unit/test_erbrecht_sources.py, tests/integration/test_inheritance_sources.py.
Interfaces: existing DeadlineSpec/FristInput and source keys bgb/erbstg/hoefev/famfg.
- [x] Verify dated official statutes with one publisher request in flight,
  >=2 second pacing, <=3 attempts/resource and <=10 minutes/publisher.
- [x] Write/run failing bgb_193/calendar, qualification and source identity tests.
- [x] Implement bgb_193 with the civil calendar; encode separately qualified
  42-day/6-month disclaimer and 3-month acquisition notification knowledge rules.
- [x] Repair verified source paths/name mappings; run focused engine/dossier and
  source store/cite/retrieval tests. Do not add source types or migrations.

### Task 2: Pure inheritance calculations

Files: modules/erbrecht/{calculators.py,parameters/inheritance.yaml,intake-schema.yaml},
tests/unit/test_erbrecht_calculators.py.
Interfaces: SDK Calculator/ParameterSource; explicit CITIZEN_INHERITANCE_FACTS block.
- [x] Write/run failing exact-share, compulsory-share, allowance/tax-band,
  statutory rounding/threshold-relief and unsupported-regime/provenance tests.
- [x] Implement qualified documented domestic succession subset, conditional
  compulsory-share arithmetic and bounded inheritance/gift tax checks with
  proposed versioned primary-source parameters, no silent default facts.
- [x] Treat ordinary compulsory-share limitation and donee limitation separately;
  refuse unsupported date regimes without inventing a new engine/SDK contract.
- [x] Run focused tests and document calculation coverage and limits.

### Task 3: Module content, drafts and deterministic evaluation

Files: remaining modules/erbrecht/ content, tests/unit/test_erbrecht_content.py,
canonical disclaimers, acknowledgement pins, prompt version/pins, API docs.
Interfaces: existing manifest/intake/dossier/templates/plain-copy/goldset formats.
- [x] Write/run failing module detail, alias, guarded-draft and content tests.
- [x] Extend experimental module 0.3.0, retaining alias and existing presets;
  add FamFG corpus scope, minimised intake, source-bound prompt and dossier.
- [x] Add compulsory-share information request and disclaimer preparation sheet,
  no testament drafting or legally effective declaration claim.
- [x] Add DE/EN/de-LS draft copy, >=15 synthetic cases including refusal cases,
  actual-draft dossier checks and retained dossier/plain evaluation reports.

### Task 4: Integration, records and final review

Files: D-080, module changelog, capability/package versions, roadmap/catalog,
API/authoring documentation and affected regression pins.
- [x] Record accepted scope and approval; update release records and limitations.
- [x] Run focused/full project tests on disposable PostgreSQL 16/pgvector, Ruff,
  mypy, module validator, purpose drift and offline dossier/plain gates.
- [x] Attempt independent whole-change review; fix reported findings and finish
  author review if external reviewer becomes unavailable; repeat invalidated checks.
- [x] Inspect final Git state and report actual results and unverified areas.

## Execution ledger

Baseline/main 05e7ca4, dedicated branch codex/wp-138-erbrecht. Owner approved
specific proposal and instructed proceeding; existing authority requires no
additional plan-approval round. Use existing checkout/environment; preserve
local AGENTS.md change. No commit/push authorization.

Pre-flight: tasks 1 and 2 own disjoint files; task 3 consumes their rule/calculator
IDs and schema. Coordinate IDs explicitly before goldset integration. One worker
owns all primary-publisher requests, avoiding aggregate concurrency.


### Implementation and supporting choices

- Tasks 1/2/3 used disjoint source/calendar, calculator and content workers.
  Root integrated shared notices, capability versions, compatibility regressions,
  records and checks. Source requests were owned by one worker; review added one
  bounded primary-source check of BGB §2353. Dated hashes cover 23 provisions.
- Dedicated branch/current checkout retained the owner AGENTS.md change. No
  commits, push, publication, dependencies, migrations, deployment ingestion or
  live inference. Existing .venv reused. Package egg-info regenerated offline so
  disclosure/evaluation identifies core 3.13.0; uv.lock's stale citizen 3.11.0 entry
  updated to 3.13.0 without changing dependencies.
- Neutral automatic preparation sheet is necessary supporting content: existing
  selector uses generic month/day type and cannot determine the legal subject.
  Explicit Auskunft/Ausschlagung sheets remain available; neutral defaults avoid
  suggesting an inheritance disclaimer for a tax-notification date.
- Living children only; no representation, childless or unsupported matrimonial
  regime. Child compulsory-share base with Zugewinn requires spouse inheritance;
  spouse compulsory share under §1371(2) is unavailable. Fractions stay exact.
  Tax covers documented relationships/acquisitions and 2026 only, with confirmed
  net basis/class, no prior gifts, foreign nexus or special assets/exemptions.
  Half/three-quarter threshold relief and statutory EUR100 rounding are tested.
- Ordinary compulsory-share and donee limitation are information-only. Existing
  date facts do not safely encode every suspension/restart/maximum-period case;
  no generic fact-model extension or unsupported definitive date was introduced.

### Verification history and review

Initial standalone pytest was sandbox-blocked from Docker; approved Docker
access enabled normal conftest to provision/migrate disposable PostgreSQL 16/
pgvector through 023. Early configuration check overlapped a deliberate pin
update; a later early run hit the module's temporarily missing declared content.
These were intermediate assembly states, not successful baseline results.

First comprehensive run: 2331 passed, 16 failed, 4 skipped. Failures traced to
intentional inheritance stub->implemented contracts (calculator/parameters/plain
copy/provenance/profile/corpus), historical golden pins, missing exact canonical
addendum inclusion and manifest capability version. Updated the affected
contracts only; retained historical v2 golden bytes, projecting only approved
inheritance FamFG and corrected gift-description differences out of comparison.
Focused follow-up: 213 passed, 1 language-order assertion failed; asserted language
membership rather than inventing an ordering contract. Next comprehensive run:
2354 passed, 4 skipped.

Fresh independent reviewer identified unrelated statutory anchors in several
synthetic cases and incomplete confirmation/year blocks. Added regressions:
8 failed/10 passed before correction,18 passed after. Corrected scenario anchors,
positive gift foreign-nexus confirmation and donee-case year. Tests now execute
the source facts blocks against literal intended amounts and refusals.
The reviewer hit the account usage limit before returning a final verdict;
independent review therefore remains incomplete. Root completed a separate
read-through of calculator/schema, calendar/source diffs, guarded defaults,
public detail/provenance and fixture contracts. No final independent approval is
claimed. No other findings or declined-to-judge list were returned.

### Check limitations

`mypy app/` with configured 3.11 target stops in installed NumPy stubs at a
Python 3.12 `type` statement. Supported CI target
`mypy app/ --python-version 3.12` passes 113 application files; no runtime or
configuration workaround. Full tests are scoped to `tests/` to avoid historical
ignored third-party cache tests. Existing four skips: removed CORS setting,
GET-intake error-path gap, and two spaCy checks without de_core_news_lg.
Existing pytest-asyncio/testcontainers/bs4 deprecations and asyncpg cancellation
warnings remain. No model installation or behavior change to suppress them.

Human legal/language review, verified promotion, deployed corpus population,
GUI/combined acceptance and live-inference quality remain pending/out of scope.
Dossier/plain gates establish deterministic preparation and rendering only.

### Final verification

Final comprehensive result and handoff Git inspection recorded below.


`pytest tests/ -q -rs`: **2363 passed, 4 skipped, 25 warnings**, 92.61 seconds,
with PostgreSQL 16/pgvector migrated through 023. Includes source store/cite/exact
retrieval, all original 33 calculator tests, public module detail, alias/provenance,
actual guarded draft rendering and corrected goldset fixture regressions.
One subsequently added three-quarter threshold-relief test passed with the focused
calculator suite: 34/34; executable behavior is unchanged after the full run.
Pending async-generator task messages also appeared at teardown; suite exit 0.

Ruff application lint/format pass; Python 3.12-target mypy passes 113 files;
calculator/new test lint/format pass. All 12 modules validate (expected proposed
parameter warnings); purpose drift passes 72 files/120 deny phrases and
`git diff --check` passes. Dossier 19/19, actual guarded neutral annex included,
all metrics 1.0. Plain 16/16 across DE/EN/de-LS; human review metadata stays draft.
Both retained reports identify core 3.13.0/module 0.3.0 in
`modules/erbrecht/goldset/reports/`. Reports carry base SHA 05e7ca4 because work is
uncommitted; this ledger identifies the tested working-tree state.

Branch `codex/wp-138-erbrecht`, HEAD 05e7ca4, based on merged WP-137/main.
No new commits or pushes; no branch upstream. Owner's AGENTS.md change preserved.
Relevant changes: inheritance module, BGB rollover/source corrections, capability/
notice/prompt pins, contracts/tests and linked records. Main was fast-forwarded
from fetched origin/main at task start; no later remote synchronization claimed.

### PR publication follow-up

Owner requested: “prepare and open a pr with this session's work.” D-080 records
commit/push/PR authorization, excluding the pre-existing AGENTS.md edit. Fetch
confirmed origin/main still at 05e7ca4, equal to branch base. Executable content
is unchanged from the final implementation checks; focused inheritance tests
are repeated before publication. Merge/release/deployment remain unauthorized.
