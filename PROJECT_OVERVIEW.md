# AuctionScout Project Overview

AuctionScout helps users research auction lots and estimate their market value. It collects lots from auction listings or an uploaded CSV, finds online listings that may be comparable, and summarizes the pricing evidence so users can make more informed buying decisions.

AuctionScout is a research and decision-support tool. It does not place bids or guarantee that an estimate reflects an item's eventual sale price.

## What it does

1. **Collects auction lots.** Users can submit an auction URL or import lots from a CSV file. Site-specific adapters support LiveAuctioneers, Urban Auctions, and iCollector; a generic adapter is available for other pages, though extraction quality may vary.
2. **Filters and organizes results.** Searches can be limited by keywords, price range, number of lots, and price sort order. Search progress and results are available in the dashboard.
3. **Researches comparable prices.** For each lot, the backend searches sources including eBay and DuckDuckGo. It can also use Google Lens for image-based search when configured or when an automatic image recheck is warranted. Optional OCR extracts clues from lot images to improve search queries.
4. **Evaluates evidence.** Candidate listings are deduplicated, scored for relevance, checked for identity conflicts, and assigned match decisions and reasons. Prices are classified by type where possible and normalized to Canadian dollars using the configured exchange rate.
5. **Estimates value and bid guidance.** The app summarizes comparable prices into low, high, and median values, along with sample size and a confidence measure. It also calculates valuation bands and acquisition or bid guidance using configured assumptions such as buyer's premium and resale costs.
6. **Keeps research reviewable.** Users can inspect comparable listings and their match explanations, accept or reject individual matches, and rerun research with a different query or image-search option.

These estimates depend on available search results, item identification, exchange-rate settings, and valuation assumptions. They should be reviewed alongside the source listings and are not appraisals or financial guarantees.

## How it is built

- **Backend:** Python 3.11+ with FastAPI. It provides the API, auction-site adapters, CSV import, research pipeline, and valuation logic.
- **Frontend:** React and TypeScript, built with Vite. It provides the dashboard for creating or importing searches, monitoring progress, sorting lots, and reviewing research.
- **Database:** SQLite via SQLAlchemy stores searches, lots, research runs, comparable listings, and user decisions.
- **Live progress:** The frontend receives search progress updates from the backend using Server-Sent Events.
- **Deployment:** Docker Compose runs the backend API and frontend web server as separate services.

## Main project areas

- `backend/app/adapters/` — auction-page extraction adapters.
- `backend/app/imports/` — CSV lot import.
- `backend/app/research/` — query building, price sources, matching, normalization, aggregation, and valuation.
- `backend/app/api/` — API endpoints for searches, lots, comparables, events, and system status.
- `frontend/src/` — the React dashboard.
- `backend/tests/` — tests for adapters, imports, matching, research sources, scoring, and valuation.

The repository also contains an older Express prototype in `server.js` with placeholder auction endpoints. The Docker Compose application uses the FastAPI backend and React frontend described above.
