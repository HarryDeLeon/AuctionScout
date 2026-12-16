# AuctionScout Agents and Development

> **⚠️ Warning:** This file replaces auto-generated Node.js/Express/MongoDB placeholders that existed before this date. If you're reading docs created before December 2024, they may describe a fictional stack. This file is the current source of truth.

## What is AuctionScout?

AuctionScout helps users research auction lots and estimate their market value. It collects lots from auction URLs or CSV uploads, finds comparable online listings, and summarizes pricing evidence to support buying decisions. 

**It is not a bidding platform.** It is a research and decision-support tool.

For the full product story, read [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md). For technical architecture and data flow, read [ARCHITECTURE.md](ARCHITECTURE.md).

## Real stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.0 async (aiosqlite), Pydantic v2/pydantic-settings, SSE (sse-starlette), BeautifulSoup4, Pillow/pytesseract.
- **Frontend:** React 18.3.1, TypeScript 5.6.3 (strict), Vite 5.4.10.
- **Database:** SQLite (file-based via SQLAlchemy).
- **Deployment:** Docker Compose (frontend on :8080, API on :8000).
- **Tests:** pytest with optional `live` marker for opt-in network tests.

## Repository layout

```
backend/app/
├── adapters/           Auction-site scrapers: liveauctioneers, urbanauctions, 
│                       icollector, generic. base.py + registry.py.
├── research/           Query building, price sources, matching, scoring, 
│                       valuation, normalization, aggregation.
│   ├── pipeline.py, aggregator.py, matcher.py, scoring.py, valuation.py,
│   │   query_builder.py, identity.py, ocr_clues.py, price_normalizer.py
│   └── sources/        eBay, DuckDuckGo, Google Lens price searches.
├── api/                Endpoints for lots, searches, comparables, events, system status.
├── imports/csv_lots.py CSV import.
├── services/pricing.py Pricing logic.
├── main.py, config.py, db.py, events.py, jobs.py, schemas.py, models.py

frontend/src/
├── App.tsx             Single-file dashboard (~800 lines, no router/state lib).
├── main.tsx
└── styles.css

backend/tests/
├── test_*.py           Flat per-module tests.
└── fixtures/html/      HTML test fixtures for offline parsing.

.claude/
├── agents/             Automated factory agents (intake, spec-writer, builder,
│                       reviewer-code/security/ui/ux, approver).
└── skills/factory/     /factory run orchestrator.

.specify/
├── memory/constitution.md    Project principles.
├── templates/spec-template.md Spec template for /speckit:specify.
└── commands/speckit/   Interactive SDD commands.

factory/               Automated pipeline state (gitignored: factory/jobs/).
specs/                 Human-designed specs before/outside the factory pipeline.
```

## Dead code — do NOT wire these into the real app

**Old Express prototype (Node.js, never used):**
- `server.js` at repo root
- `package.json` at repo root (see `frontend/package.json` for the real frontend build config)
- `webpack.config.js`, `.eslintrc.js` at repo root (legacy CJS config, doesn't cover real TS/React)
- `src/`, `public/` directories at repo root

**Legacy sample data (not wired to main.py):**
- `backend/app/models/auction.py`
- `backend/app/api/endpoints.py`
- `backend/app/api/router.py` (hardcoded sample routes, not in `main.py`'s actual routers)

**Stale dependency manifests (never hand-edit as source of truth):**
- `backend/requirements.txt`, `backend/setup.py` (use `backend/pyproject.toml` only)

## Commands

All commands verified against [README.md](README.md).

**Backend dev:**
```bash
cd backend
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Backend tests:**
```bash
cd backend
python -m pytest -m "not live"           # Default: offline tests only
python -m pytest                         # All tests including live/network tests
```

**Frontend dev:**
```bash
cd frontend
npm ci
npm run dev    # localhost:5173
```

**Frontend build:**
```bash
cd frontend
npm run build
```

**Docker (all-in-one):**
```bash
docker compose up --build -d    # Start: app on :8080, API on :8000
docker compose logs             # View logs
docker compose down             # Stop
```

**Distribution packaging (Windows):**
```bash
package-auctionscout.bat        # Writes distribution ZIP to dist/
```

**Environment variables** (optional, in untracked `.env` file or Docker `.env` next to `docker-compose.yml`):
- `SERPAPI_API_KEY` — Google Lens price search (optional; skipped if absent).
- `EBAY_ACCESS_TOKEN` — Official eBay Browse API (optional; skipped if absent).

## Conventions

### Adapters and price sources

New auction sites → `backend/app/adapters/`: implement the `base.py` interface, register in `registry.py`.
New price sources → `backend/app/research/sources/`: implement the source interface.

Do not add ad hoc scraping logic inline in `pipeline.py`.

### Testing

- Research/matching/scoring/valuation code is deterministic, testable offline without network.
- Live/network tests: use the `pytest` marker `live` and run opt-in only (`pytest -m "not live"` is the default).
- Adapter/source changes: add or update HTML test fixtures under `backend/tests/fixtures/html/` plus a corresponding `test_*.py`.

### Dependencies

- **Python:** `backend/pyproject.toml` is the only canonical manifest (includes `[dev]` extras for pytest, test fixtures). Never hand-edit `requirements.txt` or `setup.py` as a source of truth.
- **Frontend:** `frontend/package.json` is the only canonical manifest. The root `package.json` (Node/Express legacy) is never revived.

### TypeScript and frontend

- Strict mode: `tsc --noEmit` must pass (part of `npm run build`).
- Keep the single-dashboard model; do not add a router, state-management library, or new UI framework without a spec justifying it.

### Secrets

- `SERPAPI_API_KEY`, `EBAY_ACCESS_TOKEN`, and similar stay in untracked `.env`.
- Adapters and sources degrade gracefully (skip, don't crash) when optional keys are absent.

### SSE/event contract

- Changes to `backend/app/events.py` or the progress-event payload shape must update both backend and `frontend/src/App.tsx` in the same change.
- Never one side silently out of sync.

### Currency and valuation

- Comparable prices are normalized to CAD via `backend/app/research/price_normalizer.py` before aggregation.
- Valuation assumptions (buyer's premium, resale costs, exchange rate) are configurable via `config.py`/`.env`, never hardcoded in logic.

## How spec-driven work happens here

Two independent, non-overlapping flows:

### `/factory run` — Automated, GitHub-issue-driven

**Flow:** GitHub issue labeled `factory` → intake.md (scope decision) → spec.md → build → reviewers → decision.md → approve or escalate.

**State location:** `factory/jobs/<job-id>/` (gitignored runtime state).

**When to use:** Issues filed and ready for end-to-end agentic build, with no human design phase before code.

**How it works:** `.claude/agents/` reads `AGENTS.md` (or `CLAUDE.md`) first as "the canonical repo instructions" before every spec and build. Approver merges the PR if all reviewers pass.

### `/speckit:*` — Interactive, human-reviewed feature design

**Commands:** 
- `/speckit:constitution` — bootstrap or amend `.specify/memory/constitution.md` (project principles).
- `/speckit:specify` — turn a feature idea into `specs/<NNN>-<slug>/spec.md` with minimum clarifying questions, check against principles, write to specs/ directory.
- `/speckit:clarify` — reopen an existing spec to resolve specific open questions later.

**State location:** `specs/<NNN>-<slug>/` (committed project history, never `factory/jobs/`).

**When to use:** Thinking a feature through with Claude before code is touched, or before a GitHub issue even exists. When done, hand the spec to Plan Mode for direct implementation, or summarize it into a GitHub issue labeled `factory` for the automated pipeline.

**Key rule:** These two flows never write into each other's directories. `factory/jobs/` is isolated from `specs/`.

## Project principles

Read [.specify/memory/constitution.md](.specify/memory/constitution.md) for the non-negotiables:

1. **Adapter/source plugin pattern is mandatory** for new auction sites or price sources.
2. **Scoring, valuation, matching stay deterministic and offline-testable.**
3. **Adapter/source changes need HTML test fixtures** under `backend/tests/fixtures/html/`.
4. **One dependency manifest per language** (`pyproject.toml` and `frontend/package.json` only).
5. **Frontend stays dependency-light** (no new router/state-lib without spec justification; strict TS must pass).
6. **No secrets in code** — keys via untracked `.env`, graceful degradation when absent.
7. **SSE/event contract stays in sync** (backend + frontend together).
8. **Currency/valuation correctness** (normalize to CAD, keep assumptions configurable).

## Documentation map

- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — What AuctionScout does and why.
- [ARCHITECTURE.md](ARCHITECTURE.md) — Technical architecture, data flow, DB model.
- [SETUP.md](SETUP.md) — Environment setup and factory dashboard.
- [README.md](README.md) — End-user run instructions and dev commands.
- [.specify/memory/constitution.md](.specify/memory/constitution.md) — Project principles for all SDD work.
