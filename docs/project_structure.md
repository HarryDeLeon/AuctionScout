# AuctionScout Repository Structure

AuctionScout is an auction lot research and valuation tool. This document outlines the actual repository structure for contributors.

## Overall structure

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
docs/                  Documentation (you are here).
```

## Key directories

**Backend application** (`backend/app/`):
- **adapters/** — Auction-site scrapers follow the plugin pattern (see `base.py` interface and `registry.py` routing).
- **research/** — Query building, price searching, matching, scoring, valuation, price normalization, and result aggregation.
- **api/** — FastAPI endpoints for searches, lots, comparables, events (SSE), and system status.
- **imports/** — CSV lot import logic.
- **services/** — Business logic services (pricing).

**Frontend application** (`frontend/src/`):
- Single-dashboard React app in `App.tsx` (~800 lines, no router or state-management library).
- Plain CSS styling.

**Testing** (`backend/tests/`):
- Flat per-module test files.
- HTML fixtures for offline (non-network) testing of adapters and price sources.

**Specification-driven development**:
- **Automated flow** — `.claude/agents/` + `/factory run` (GitHub-issue-driven).
- **Interactive flow** — `/speckit:specify`, `/speckit:constitution`, `/speckit:clarify` (human-designed specs before code).

## For more details

- **What AuctionScout does:** See [PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md).
- **Technical architecture and data flow:** See [ARCHITECTURE.md](../ARCHITECTURE.md).
- **Development commands and conventions:** See [AGENTS.md](../AGENTS.md).
- **Project principles:** See [.specify/memory/constitution.md](../.specify/memory/constitution.md).
- **Environment setup and factory dashboard:** See [SETUP.md](../SETUP.md).