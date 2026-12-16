# AuctionScout Project Constitution

Non-negotiable principles for all AuctionScout work, whether in the automated `/factory run` pipeline or the interactive `/speckit:*` SDD flow.

## Principles

### 1. Adapter and source plugin pattern is mandatory

New auction sites → `backend/app/adapters/`; implement the `base.py` interface and register in `registry.py`.
New price sources → `backend/app/research/sources/`; implement the source interface.

Do not add ad hoc scraping logic inline in `pipeline.py` or one-off adapters that don't follow the pattern.

**Why:** Keep adapters and sources composable, testable, and replaceable without touching the core pipeline.

### 2. Scoring, valuation, and matching stay deterministic and testable offline

`backend/app/research/scoring.py`, `valuation.py`, `matcher.py`, and `price_normalizer.py` are pure functions over their inputs: no wall-clock-dependent branching, no hidden network calls, no side effects.

This ensures they're unit-testable offline and their results are reproducible.

**Why:** Reproducibility and testability are foundational. The default test run is `pytest -m "not live"` — no network required. Deterministic logic is easier to debug and maintain.

### 3. Adapter and source changes require HTML test fixtures

Any change to `backend/app/adapters/` or `backend/app/research/sources/` must add or update HTML test fixtures under `backend/tests/fixtures/html/` and a corresponding `test_*.py` with offline tests.

Live/network tests use the pytest marker `live` and run opt-in only (`pytest -m "not live"` is the default).

**Why:** Offline fixtures enable fast, repeatable tests that don't depend on external sites remaining online or unchanged. Live tests are the exception, not the rule.

### 4. One dependency manifest per language

**Python:** `backend/pyproject.toml` is the only canonical manifest (includes `[dev]` extras for pytest and test fixtures).
**Frontend:** `frontend/package.json` is the only canonical manifest.

Never hand-edit `backend/requirements.txt`, `backend/setup.py`, or the root `package.json` as a source of truth. They are stale legacy files.

**Why:** A single source of truth prevents version divergence and accidental dependency drift.

### 5. Frontend stays dependency-light

Do not add a router, state-management library, or new UI framework without a spec explicitly justifying it.

Strict TypeScript (`tsc --noEmit`) must pass as part of `npm run build`. Keep the single-dashboard model (`frontend/src/App.tsx`).

**Why:** The app is a single-screen research dashboard, not a multi-page SPA. Minimal dependencies reduce maintenance and attack surface; strict TypeScript catches errors early.

### 6. No secrets in code

API keys (`SERPAPI_API_KEY`, `EBAY_ACCESS_TOKEN`, etc.) live in untracked `.env` files, never hardcoded.

Adapters and sources degrade gracefully (skip the feature, don't crash) when optional keys are absent.

**Why:** Security and flexibility. Users can run AuctionScout without all optional integrations.

### 7. SSE (Server-Sent Events) contract stays in sync

Changes to `backend/app/events.py` or the progress-event payload shape must update both the backend and `frontend/src/App.tsx` in the same change.

Never one side out of sync.

**Why:** Real-time progress updates are core to the UX. Broken sync makes the app feel broken or stuck.

### 8. Currency and valuation correctness

Comparable prices are normalized to CAD via `backend/app/research/price_normalizer.py` before aggregation and valuation.

Valuation assumptions (buyer's premium, resale costs, exchange rate) are configurable via `config.py`/`.env`, never hardcoded in logic.

**Why:** Accuracy in valuation is the core business logic. Configurability lets users adjust for their own business rules without code changes.

---

**When to invoke this constitution:** The `/speckit:specify` command reads this file to check drafts for conflicts with principles 1–8. The factory's `spec-writer.md` agent also reads it as part of scope validation.
