# Spec template for AuctionScout features

Use this template when designing a feature with `/speckit:specify`. Each section helps define the work clearly and ensure alignment with project principles.

---

# [Feature title]

Status: Draft | Ready | In progress | Done
Date / Author

## Summary

3–5 short bullets: what is being built and why.

## Background / Problem

Why this is needed now; what triggered it. What problem does it solve or what opportunity does it create?

## Primary scenario

Plain-language walkthrough of the main user flow. Include concrete examples (e.g., "User enters auction URL, clicks Search, dashboard shows lots in a table sorted by estimated value.").

If the feature has secondary scenarios (alternative flows, edge cases), describe them separately after the primary one.

## Requirements

Numbered list of what must be true when the work is done.

Format: `FR-NN: Requirement statement.` (e.g., `FR-01: Adapter must handle LiveAuctioneers catalog pages with 50+ lots.`)

## Key entities / code touched

Files, components, DB models/tables involved. Cite real paths relative to the repo root.

**Example:**
- Backend: `backend/app/adapters/liveauctioneers.py` (new scraper logic)
- Database: `Lot`, `ComparableListings` models in `backend/app/models.py`
- Frontend: `frontend/src/App.tsx` (UI for lot table)
- Tests: New fixtures in `backend/tests/fixtures/html/liveauctioneers_*.html`

## Out of scope

What a reasonable implementer might be tempted to add but must not (including everything the intake or /speckit:specify flow explicitly descoped).

**Example:**
- Do not add a router or multi-page navigation.
- Do not modify the factory pipeline configuration.
- Do not introduce new external dependencies (Python libraries, npm packages) without prior approval.

## Test plan

What tests this change needs and where they live.

**Example:**
- Unit tests for the new adapter in `backend/tests/test_liveauctioneers_adapter.py` (using HTML fixtures, offline).
- Integration test for CSV import with the new field in `backend/tests/test_imports_csv_lots.py`.
- Manual test: load a LiveAuctioneers URL in the dev frontend and confirm lots appear correctly.

## Assumptions

Decisions made where the request was ambiguous or required judgment calls, each with a one-line reason.

**Example:**
- Assume buyer's premium is 15% (can be configured later; hardcoding for now speeds development).
- Assume all prices in search results are in USD (normalized to CAD; source currency detection deferred).

## Acceptance criteria

Numbered, each one observable behavior plus how to verify it.

**Example:**
1. LiveAuctioneers adapter extracts lot title and image from catalog pages: run `pytest backend/tests/test_liveauctioneers_adapter.py -v` and confirm all tests pass.
2. Frontend displays extracted lots in the lot table: start `npm run dev` in `frontend/`, load a LiveAuctioneers URL in the Search input, and confirm the table shows the lots.
3. TypeScript builds without error: run `npm run build` from `frontend/` and confirm no `tsc` errors.

---

**How to use this template:**

1. Copy this markdown.
2. Fill in each section.
3. Run `/speckit:specify` on your draft (paste the content when prompted).
4. The command will check your draft for conflicts with the [constitution](.specify/memory/constitution.md) and ask clarifying questions if needed.
5. When done, the spec is written to `specs/<NNN>-<slug>/spec.md`.

**Next steps after the spec is done:**
- Hand it to Claude Code's Plan Mode for direct implementation, or
- File a GitHub issue labeled `factory` summarizing the spec, and use `/factory run` to run the automated pipeline.

The two flows never write into each other's directories (`specs/` vs. `factory/jobs/`).
