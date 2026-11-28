# Citizen Deployment Guide

**Current status (2026-11-28, D-082):** Owner-evaluated, approved and supported within the documented scope. Legal-area modules use tier `verified`; `andere` remains an approved routing-only catch-all at tier `experimental`. Earlier implementation snapshots below describe pre-approval status. This approval does not assert deployment ingestion, live-inference measurements, GUI acceptance or a processing lawful basis.


**Version: 1.3.1 | 2026-11-25** — D-069: startup/session TODO blocks further
module implementation; deployment enablement is not session selection.
Previous: 1.3.0 | 2026-11-17 — P12 backend: release step 7 (plain gate, GUI
proxy upload limit, local inference status).
Previous: 1.2.0 | 2026-11-17 — P11: module platform operations (update channel,
corpus watch, out-of-tree modules, MCP). 1.1.0 | 2026-08-25

Production deployment of the Citizen legal reasoning engine on VPS.

## First implementation TODO: module selection and session restore

Complete [TODO.md](TODO.md), step 1, **before implementing further legal-area
modules**. [D-069](docs/decisions/D-069-module-selection-and-session-restore.md)
requires all modules, including Sozialrecht, to be peers with none preselected
or loaded automatically. GUI/desktop startup presents all modules for loading
selection; returning users can explicitly choose **Restore last session** or
start a new selection. Deployment enablement controls availability, not the
user's session scope.

[D-070](docs/decisions/D-070-explicit-backend-module-scope.md) removes the
backend module default and REST/MCP preference fields. Remove obsolete
`DEFAULT_MODULE` entries from existing `.env` files on upgrade: unknown file
settings are rejected. No enabled module is required merely to be a default;
manifest, compatibility and tier/explicit-enablement checks still apply.
Clients must pass explicit scope. Empty/unusable legal-analysis scope permits
deterministic preparation only, with no legal retrieval/inference. Corpus
sources must be explicitly configured; unconfigured and saved empty selections
mean no ingestion. GUI chooser/local-session work and cross-repository
acceptance remain with the owner and keep TODO step 1 incomplete.

---

## Target Infrastructure

| Item | Value |
|---|---|
| **Host** | 37.60.240.152 |
| **OS** | Ubuntu 24.04 |
| **User** | opencode (sudo) |
| **Domain** | workbench.gronowski.cc |
| **DNS** | Cloudflare proxy → VPS |
| **TLS** | Let's Encrypt via certbot --nginx |
| **Disk** | 96 GB |
| **RAM** | 11 GB |

---

## Architecture

```
Internet → Cloudflare (HTTPS) → VPS nginx :443
                                  ├─ /health → proxy_pass http://127.0.0.1:8001
                                  ├─ /api/*  → proxy_pass http://127.0.0.1:8001
                                  ├─ /api/v1/analyze → SSE (no buffering, 540s timeout)
                                  └─ /static/* → entfallen (API-only, D-025)

Docker Compose:
  ┌─ citizen-db-1 (pgvector/pgvector:pg16)
  │  └─ port 5432, bound to 127.0.0.1
  │  └─ data volume: citizen_pgdata
  └─ citizen-citizen-app-1 (Dockerfile build)
     └─ port 8000 → host 8001 (127.0.0.1 only)
     └─ env_file: .env
```

---

## Deployment Procedure

### 1. Transfer project files

```bash
rsync -avz --exclude='.venv' --exclude='.git' --exclude='logs' \
  --exclude='uploads' --exclude='node_modules' --exclude='test.db' \
  --exclude='.env' /path/to/citizen/ opencode@37.60.240.152:/home/opencode/citizen/
```

### 2. Create production .env

Copy `.env.example` and fill in all values. Critical variables:

```bash
DATABASE_URL=postgresql+asyncpg://citizen_user:<PASSWORD>@db:5432/citizen_db
OPENROUTER_API_KEY=sk-or-v1-...
```

Leave `DISCLAIMER_VERSION` unset (or equal to the shipped default): it is the
acknowledgment version of `DISCLAIMER_DE/EN.md` (`v3.12.0` since WP-96), and a
value pinned in `.env` overrides the default after an upgrade.

### 3. Create docker-compose.override.yml

Overrides for production — DB credentials, named volume, restart policy:

```yaml
services:
  db:
    environment:
      POSTGRES_USER: citizen_user
      POSTGRES_PASSWORD: <PASSWORD>
      POSTGRES_DB: citizen_db
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:5432:5432"

  citizen-app:
    ports:
      - "127.0.0.1:8001:8000"
    restart: unless-stopped

volumes:
  pgdata:
```

### 4. Configure nginx

```nginx
# /etc/nginx/sites-available/workbench.gronowski.cc
server {
    listen 80;
    server_name workbench.gronowski.cc;

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # SSE streaming for /api/v1/analyze (main analysis)
    # 540s per D-017: nginx proxy timeout must exceed the pipeline budget
    # (PIPELINE_TIMEOUT_SEC = 480s), which must exceed the sum of per-call
    # stage timeouts.
    location /api/v1/analyze {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_read_timeout 540s;
        proxy_send_timeout 540s;
    }

    # SSE streaming for /api/v1/goldset (Prüfstand demo analysis)
    location /api/v1/goldset {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_read_timeout 540s;
        proxy_send_timeout 540s;
    }
}
```

Enable the site and disable default:

```bash
sudo ln -sf /etc/nginx/sites-available/workbench.gronowski.cc /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

### 5. Get Let's Encrypt certificate

```bash
sudo certbot --nginx -d workbench.gronowski.cc
```

Auto-renewal is configured by certbot automatically.

### 6. Build and start

```bash
cd /home/opencode/citizen
docker compose -f docker-compose.yml -f docker-compose.override.yml up -d --build
```

### 7. Verify

```bash
# Health check
curl https://workbench.gronowski.cc/health
# → {"status":"ok","version":"v2.0.0"}

# Verify DB tables
docker exec citizen-db-1 psql -U citizen_user -d citizen_db -c "\dt"
# → 15 tables (alembic_version, cache_entry, case_run, case_run_area, ...)

# Check disclaimer version
curl https://workbench.gronowski.cc/api/v1/meta/disclaimer/version
# → {"version":"v3.0.0"}

# Check active profile
curl https://workbench.gronowski.cc/api/v1/meta/active-profile
# → {"profile":"eu-avv","label":"EU-AVV (Default — NGO Build)",...}
```

---

## Operations

### Restart

```bash
docker compose -f docker-compose.yml -f docker-compose.override.yml restart citizen-app
```

### View logs

```bash
docker logs -f citizen-citizen-app-1
```

### Database access

```bash
docker exec -it citizen-db-1 psql -U citizen_user -d citizen_db
```

### Rebuild after code changes

```bash
cd /home/opencode/citizen
# Sync updated files first, then:
docker compose -f docker-compose.yml -f docker-compose.override.yml down
docker compose -f docker-compose.yml -f docker-compose.override.yml build --no-cache citizen-app
docker compose -f docker-compose.yml -f docker-compose.override.yml up -d
```

### SSL renewal check

```bash
sudo certbot renew --dry-run
```

---

## Known Issues & Fixes Applied

### D-001: Missing asyncpg dependency
`asyncpg>=0.29.0` added to `pyproject.toml` dependencies.

### D-002: Missing pgvector Python package
`pgvector>=0.3.0` added to `pyproject.toml` dependencies.

### D-003: Docker port conflict (8000)
Resolved by mapping container port 8000 to host port 8001 in the override file, and updating nginx proxy_pass.

### D-004 / D-024: Migration DAG — resolved as single linear chain
Historically the tree had two branches (PG 001→006 and SQLite 007→010), which made
`alembic upgrade head` fail with "Multiple head revisions are present."
Since D-024 (2026-08-25) the SQLite branch is deleted; a new migration `012_pg_collapse_sqlite_branch`
folds its schema content (CHECK constraint update, regime/notes, pii_mapping) into the
single linear PG chain: **001 → … → 006 → 011_pg → 012 → 013_legal_module** (WP-94:
`legal_module` table, `case_run_area` module binding). `alembic upgrade head` is unambiguous.

### D-005: Missing schema columns (regime, notes, pii_mapping)
Migrations 008–010 (on the SQLite branch) add columns to `legal_parameter` and
`case_run` that the PostgreSQL branch (001→006) does not include. Applied manually
via `ALTER TABLE` DDL on the production database. Superseded by idempotent migration
`012_pg_collapse_sqlite_branch`, which applies the same changes safely on any fresh or
already-patched database.

### D-006: alembic upgrade deadlock during startup
`alembic_command.upgrade()` called via `asyncio.to_thread()` from inside uvicorn's
lifespan handler causes an event-loop deadlock (asyncpg + greenlet conflict across
threads). Fixed by running alembic in a subprocess instead (`asyncio.create_subprocess_exec`).

### D-007: Docker HEALTHCHECK interval
The Docker HEALTHCHECK runs `curl http://localhost:8000/health` every 30 seconds.
During initial startup (before lifespan completes), the /health endpoint may not
respond, causing the container to be marked unhealthy. The lifespan now completes
in ~2 seconds, so this is not an issue in practice.

---

## Upgrade Path

When deploying a new version:

1. Sync code to VPS
2. Rebuild the Docker image
3. If database schema changed, the auto-migration handles it on startup
4. Verify health endpoint and key API routes
5. If the release bumps `DISCLAIMER_VERSION` (e.g. WP-96: `v0.1.0` → `v3.12.0`),
   check that `.env` does not pin the old value; clients must re-acknowledge
   (`X-Disclaimer-Ack`) — requests with the old version answer 403

6. Core 3.3.0 (P11) adds migration `015_module_platform` (tables
   `module_update`, `corpus_source_watch`) — applied by the startup
   auto-migration like every other step of the chain

7. Core 3.4.0 (P12 backend) adds no migration and no setting. Before a
   release, run the offline plain-language gate
   (`python -m eval.plain_eval --module sozialrecht`); a consumer UI
   (`playa77/citizen-gui`) in front of the API needs `client_max_body_size`
   ≥ 26m on its nginx (`docs/citizen-gui-checkup.md`). Local inference
   (`INFERENCE_PROFILE=on-prem`) is configured but disabled until measured:
   `docs/consumer-inference-wp124.md`

---

## Module platform operations (core 3.3.0, P11)

All commands run inside the app container
(`docker compose exec citizen-app …`) or the project venv.

### Signed parameter updates (WP-111)

Parameter corrections between releases arrive as a signed feed (two static
files, e.g. GitHub release assets: `<feed>.json` and `<feed>.json.sig`).

1. Once: add the maintainer's published release key to
   `config/update-trust.yaml` (`UPDATE_TRUST_FILE`). The shipped file is
   empty — until a key is added, no feed verifies.
2. Check, then apply (one transaction: parameter rows + ledger row):

   ```bash
   python -m scripts.module_update apply https://…/sozialrecht-update-3.json --dry-run
   python -m scripts.module_update apply https://…/sozialrecht-update-3.json
   ```

3. Restart the app so provenance `parameter_set` ids include the feed
   (`…+<valid_from>.u<serial>`); `python -m scripts.module_update status`
   lists what was applied. A feed with a serial at or below the last applied
   one is refused (rollback/replay); a re-run of the same feed is a no-op.

Re-seeding module files (`scripts.seed_module_parameters`) never reverts a
value a feed wrote; the next module release carries it in its files.

### Daily corpus change detection (WP-113)

```bash
python -m scripts.corpus_watch --ingest        # cron/systemd timer, once a day
```

Checks the statute sources of the effective corpus selection against
`gii-toc.xml` and each source's `xml.zip` validators; `--ingest` re-ingests
what changed (needs the embedding key). The first run records a baseline.
Example crontab line (04:17 daily, container-local time):

```
17 4 * * * cd /app && python -m scripts.corpus_watch --ingest >> /var/log/citizen-corpus-watch.log 2>&1
```

Case law (BSG via rechtsprechung-im-internet.de, declared by verified modules
in `corpus.yaml` `case_law`) is opt-in: `python -m scripts.corpus_watch
--case-law bsg`. Once ingested, `sozialrecht` retrieves it — rerun the
goldset gate after the first ingestion.

### Out-of-tree modules (WP-112)

`pip install` a package that registers a `citizen.modules` entry point; it
loads at tier `community` and stays disabled until listed in
`ENABLED_MODULES` (JSON list controlling deployment availability). Until the
first TODO is implemented, the backend still requires its legacy fallback
module to be in that list; this is not a user/session selection. Validate it first:
`python -m scripts.validate_module --module <id>`. Enabled out-of-tree code
that imports core internals refuses startup.

### MCP surface (WP-116, optional)

`python -m app.mcp` runs a read-only MCP server on stdio for a local MCP
client (it opens no port). It needs the same configuration as the app
(`.env`, database for corpus tools).

---

## Backup

The PostgreSQL data lives in the named Docker volume `citizen_pgdata`. To back up:

```bash
docker exec citizen-db-1 pg_dump -U citizen_user citizen_db | gzip > citizen_db_$(date +%Y%m%d).sql.gz
```


### WP-133 upgrade notes (core 3.8.0)

Apply the single Alembic chain through migration 019 before using the new
`egbgb`/`eu261` corpus source keys. Update an explicitly pinned application
`DISCLAIMER_VERSION` to `v3.12.0`; existing acknowledgements require renewal.
Seed the approved module parameters using the established procedure before
calculator use; the base-rate snapshot ends on 2026-12-31 and must not be
extrapolated. Deployment enablement never selects a module for a session.

Actual ingestion and embeddings are separate operator actions. Select sources
explicitly; inspect publisher access and resulting corpus health before use.
EUR-Lex direct fetching returned challenge/empty responses during implementation;
the adapter refuses these and its raw-publisher compatibility remains unverified.
Do not bypass publisher restrictions or treat parser fixtures as populated data.
This package authorizes no deployment or live inference. Owner promotion is recorded in D-082.


### WP-134 upgrade notes (core 3.9.0)

Apply `alembic upgrade head` to extend the existing chain through migration
020 (OWiG, StVG, StVO, BKatV, FeV, StPO source types). The guarded downgrade
refuses while traffic sources remain stored. Set `DISCLAIMER_VERSION` to
`v3.12.0` and obtain renewed acknowledgement. The approved/supported peer module is now `verified` (D-082) and eligible under the existing provider tier policy; user session selection remains explicit.

No corpus is populated by upgrading. Explicitly select ingestion sources when
needed. BKatV/FeV/StVO annexes and tables are omitted by the paragraph scraper;
source availability does not establish complete sanction/point coverage.
Traffic parameters expire after 2026-12-31 without fallback; owner approval is recorded under D-082. No live-inference result or deployment
readiness claim accompanies this package.

### WP-135 upgrade notes (core 3.10.0)

Run `alembic upgrade head` on the existing PostgreSQL 16/pgvector database:
migration 021 adds `famfg`, `uvg`, `minuhv`; downgrade refuses while these
source records exist. Existing data is retained. Obtain renewed disclaimer
acknowledgement `v3.12.0`; prompt set 3.8.0 and module API 3.8 identify the change.
The approved/supported Familienrecht module follows existing deployment tier rules;
enablement does not select or load it. Its three new federal sources plus
BGB/ZPO require explicit source selection and deployment ingestion to support
retrieval. No deployment population or embeddings were performed in this work.
Bounded 2026 approved parameters do not cover 2027 or establish entitlement.
No guideline table/self-retention data is bundled while OQ-7 remains open.
Sorge/Umgang and Kindeswohl need individual referral; owner approval is recorded in D-082; live quality measurements remain separate. See D-077 and the module README.

### WP-136 residence/asylum module

Core 3.11.0/module API 3.9 adds `aufenthaltsrecht` 0.1.0 and migration
`022_residence_sources`. Apply the single existing migration chain; downgrade
refuses while new source rows exist. Deployment enablement never selects or
loads this module for a user. No corpus population is performed by this change.
Current disclaimer acknowledgement is `v3.12.0`, requiring renewed acknowledgement.

Static AR/FA/UK/TR/RU module copy is owner-reviewed (D-082); core notices retain their separate draft review status. GUI RTL,
accessibility and P12 acceptance remain separate. State-law automatic remedy
selection, old-law and transition asylum regimes are unavailable and require
individual advice; source/parser support does not mean complete legal coverage.
Do not run live inference/evaluation with developer-agent credentials.

### Current module approval and upgrade state (D-082)

Set an explicitly pinned `DISCLAIMER_VERSION` to `v3.12.0` and obtain renewed acknowledgement. Apply the existing Alembic chain and use the established module-parameter seeding procedure to update stored review metadata. These source changes do not update an existing deployment automatically. All eleven legal-area modules now have tier `verified`, making them eligible by default in provider mode unless `ENABLED_MODULES` overrides the set. `andere` remains routing-only at technical tier `experimental`. Session selection remains explicit. Strafrecht's local-only inference and separate lawful-basis requirements remain unchanged.
