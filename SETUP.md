# AuctionScout Setup Guide

This document provides instructions for setting up and running the AuctionScout project.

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

For the complete layout and conventions, see [AGENTS.md](AGENTS.md).

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/AuctionScout.git
   cd AuctionScout
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Run the development server:**
   ```bash
   npm run dev
   ```

4. **Build for production:**
   ```bash
   npm run build
   ```

5. **Run tests:**
   ```bash
   npm test
   ```

6. **Lint code:**
   ```bash
   npm run lint
   ```

## Factory Setup

The project includes a complete software factory setup that can be used to automate development tasks:

1. **Run the factory:**
   ```
   /factory run
   ```

2. **Monitor progress:**
   - Visit `http://localhost:3000/factory/dashboard.html` to view the factory dashboard
   - The dashboard shows all active jobs and their current status

## Interactive spec-driven development

Before diving into code, design a feature using the `/speckit:*` commands:

- `/speckit:specify` — Turn a feature idea into a detailed spec (`specs/<NNN>-<slug>/spec.md`), with clarifying questions and principle checks.
- `/speckit:constitution` — Amend project principles (`.specify/memory/constitution.md`).
- `/speckit:clarify` — Reopen an existing spec to resolve specific open questions.

When the spec is ready, either hand it to Claude Code's Plan Mode for direct implementation, or file a GitHub issue labeled `factory` to run the automated `/factory run` pipeline.

For details, see [AGENTS.md](AGENTS.md) and [.specify/memory/constitution.md](.specify/memory/constitution.md).

## Development guidelines

- Follow the conventions in [AGENTS.md](AGENTS.md) and [.specify/memory/constitution.md](.specify/memory/constitution.md).
- Backend adapters and price sources follow the plugin pattern (see [ARCHITECTURE.md](ARCHITECTURE.md)).
- Run tests offline by default: `pytest -m "not live"` in `backend/`.
- Keep TypeScript strict; `tsc --noEmit` must pass as part of `npm run build`.
- Secrets (API keys) go in untracked `.env`, never in code.

## Technologies

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.0 async, Pydantic v2.
- **Frontend:** React 18, TypeScript 5.6, Vite 5.4, plain CSS.
- **Database:** SQLite (file-based).
- **Testing:** pytest with optional `live` marker.
- **Deployment:** Docker Compose.