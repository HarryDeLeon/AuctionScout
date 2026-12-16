# AuctionScout Technical Architecture

## Overview

AuctionScout is a Python/FastAPI backend + React/TypeScript frontend application for researching auction lot prices. The system processes user-submitted auction URLs or CSV lot lists, searches for comparable online prices, and aggregates the results into valuation estimates.

## Data flow — from lot to valuation

1. **Input:** User provides an auction catalog URL or CSV file.
2. **Extraction:** Site-specific adapter scrapes the catalog page, extracting lot details (title, image, description) or CSV is parsed.
3. **Lots stored:** Lot records created in the database (search → lots relationship).
4. **Research pipeline:** For each lot, the backend:
   - Builds a search query from the lot title and description.
   - Queries price sources (eBay, DuckDuckGo, Google Lens for images).
   - Collects candidate comparable listings.
   - **Matching:** Scores candidates for relevance, checks for identity conflicts (same listing counted twice?), decides accept/reject.
   - **Scoring:** Ranks matches by confidence and relevance.
   - **Normalization:** Extracts price, type (asking, actual sale, estimated), currency; normalizes to CAD.
   - **Aggregation:** Collects all results, computes low/median/high, sample size, confidence bands.
5. **Valuation:** Given aggregated comparables + user's assumptions (buyer's premium, resale costs, exchange rate), calculates bid guidance and acquisition cost estimates.
6. **Progress updates:** Backend sends SSE (Server-Sent Event) progress updates to frontend in real-time.
7. **Frontend display:** Dashboard shows lot list, search progress, and valuation results. Users can review individual comparable listings, accept/reject matches, and trigger re-research.

## Adapter plugin architecture

### Location
`backend/app/adapters/`

### Interface (base.py)

Adapters parse auction catalog pages and extract lot records. Each adapter implements:

- `extract_lots(url: str, session: aiohttp.ClientSession) -> List[Lot]` — Fetch the page at `url` and return parsed lot records.
- Configuration for the site (URL patterns, selectors).

### Registry (registry.py)

The registry maps site URL patterns to adapter classes. When a new auction URL is submitted, the registry checks the URL against patterns and routes to the correct adapter.

**Adding a new site:**
1. Create a new file in `backend/app/adapters/my_site.py` implementing the `base.py` interface.
2. Register the site and URL patterns in `registry.py`.
3. Add HTML test fixtures for the site's catalog page format in `backend/tests/fixtures/html/my_site_*.html`.
4. Write `backend/tests/test_my_site_adapter.py` with offline tests (using the fixtures).

## Price-source plugin architecture

### Location
`backend/app/research/sources/`

### Interface

Price sources query external search APIs (eBay, DuckDuckGo, Google Lens) and return candidate comparable listings. Each source implements:

- `search(query: str) -> List[Comparable]` — Execute a price search and return candidate listings.
- Configuration (API keys, rate limits, result limits).

### Registry

`backend/app/research/pipeline.py` orchestrates calls to all configured price sources, collects results, and passes them to the matching and scoring pipeline.

**Adding a new price source:**
1. Create a new file in `backend/app/research/sources/my_source.py` implementing the source interface.
2. Register the source in the pipeline's source list.
3. Add tests with mock/offline fixtures (or use the `pytest` marker `live` for opt-in live tests).

## Database model overview

SQLite (via SQLAlchemy) stores:

- **searches** — User-initiated research sessions (URL or CSV import, filters applied, creation date).
- **lots** — Individual auction items within a search (title, description, image, estimated lot value).
- **research_runs** — One per lot per search attempt (tracks progress, state, results).
- **comparable_listings** — Candidate online listings found for a lot (source, URL, title, price, type, currency, extracted on a specific date).
- **match_decisions** — User reviews and accepts/rejects individual comparables; stores the decision and reason.

## API endpoints (backend/app/api/)

- `searches` — List, create, delete searches; get search status.
- `lots` — List lots in a search, filter by keyword/price range.
- `comparables` — List comparables for a lot, filter by match status.
- `events` — SSE endpoint for progress updates during active research.
- `system` — Health check, configuration status (API keys present?).

Frontend calls these endpoints via `fetch()` in `frontend/src/App.tsx`.

## Frontend architecture

### Single-component design

`frontend/src/App.tsx` (~800 lines) is the entire UI: no router, no state-management library (React hooks only), no component tree.

**Key components within App.tsx:**
- Lot table with sorting/filtering.
- Search controls (URL input, CSV import, keyword filters, price range).
- Comparable listings details modal.
- Match decision/recheck controls.
- Real-time progress bar (via SSE events).

**Styling:** `frontend/src/styles.css` (plain CSS, no preprocessor).

### Why no router/state lib?

The app is a single-screen dashboard. No distinct pages, no complex state sync. Keep strict TypeScript, plain CSS, and minimal dependencies.

## Development conventions

### Testing

- **Offline unit tests (default):** `pytest -m "not live"` — no network, uses HTML fixtures.
- **Live smoke tests (opt-in):** `pytest` (all tests) or `pytest -m live` — hits real eBay/DuckDuckGo APIs.
- **Frontend:** No test harness configured; manual testing in the dev server (`npm run dev`).

### TypeScript

- Strict mode enabled (`tsconfig.json: strict: true`).
- `npm run build` includes `tsc --noEmit` before bundling — must pass.

### Determinism

Scoring, matching, valuation logic must be pure functions over their inputs — no wall-clock branching, no hidden network calls. This ensures offline testing and reproducible results.

## Deployment

**Docker Compose:**
- Backend (FastAPI): port 8000.
- Frontend (Vite static server): port 8080.
- Shared SQLite database volume.

**Environment variables** (`.env` file, never committed):
- `SERPAPI_API_KEY` — Google Lens price search (optional).
- `EBAY_ACCESS_TOKEN` — eBay Browse API (optional).

Sources that lack required keys degrade gracefully (skip, don't crash).

---

For product context, read [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
For development setup, read [README.md](README.md).
For conventions and principles, read [AGENTS.md](AGENTS.md) and [.specify/memory/constitution.md](.specify/memory/constitution.md).
