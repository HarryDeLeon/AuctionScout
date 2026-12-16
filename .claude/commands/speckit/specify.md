---
name: speckit:specify
description: Turn a feature idea into a detailed spec (specs/<NNN>-<slug>/spec.md) with clarifying questions, principle checks, and handoff guidance.
---

# /speckit:specify

Design a feature before code is touched.

## What this does

1. Asks you to briefly describe the feature you want to build.
2. Asks clarifying questions to fill in the spec template (background, scenarios, requirements, test plan, assumptions, acceptance criteria).
3. Reads [.specify/memory/constitution.md](../../.specify/memory/constitution.md) and checks your draft against all 8 principles.
4. If conflicts found, asks you to resolve them or explains why they're blocking.
5. Determines the next spec number (`<NNN>`) by looking at existing `specs/` directories.
6. Writes `specs/<NNN>-<slug>/spec.md` with the full specification.
7. Prints two handoff options.

## Example

```
/speckit:specify

You: "Add Google Lens rate-limit backoff logic."

The command asks clarifying questions, checks against principles,
then writes specs/001-google-lens-rate-limit/spec.md.

Output: "✅ Spec ready. Next step (pick one):
- Option A: Use Plan Mode directly to implement.
- Option B: File a GitHub issue, then run /factory run with factory label."
```

## When to use

- **Before code:** Design features with Claude conversationally.
- **Complex changes:** Anything touching adapters, pipeline, frontend, or DB.
- **Uncertain scope:** When you're not sure what's in scope.

## Skip for

- **Trivial changes:** Typos, constant adjustments; use Plan Mode directly.
- **Obvious bug fixes:** If the fix is clear, implement and PR it.

## Handoff paths

**Option A — Direct implementation:**
Use Plan Mode directly. Fast, no formal review.

**Option B — Automated pipeline:**
File a GitHub issue labeled `factory`, then `/factory run`.
Slower but includes code/security/UX review.

Use Option B for breaking changes, security features, multi-team work.
Use Option A for bug fixes and quick features.

## Principles check

Specs are validated against [.specify/memory/constitution.md](../../.specify/memory/constitution.md):

1. Adapter/source plugin pattern required.
2. Scoring/valuation must be deterministic and testable offline.
3. Test fixtures required for adapter/source changes.
4. One dependency manifest per language (pyproject.toml, frontend/package.json).
5. Frontend stays light; no new router/state-lib without justification.
6. No secrets in code; use .env.
7. SSE contract in sync (backend + frontend together).
8. Currency normalized to CAD; assumptions configurable.

If your spec violates a principle, you'll be asked to resolve it.

---

**See also:**
- [specs/](../../specs/) — existing specs and numbering.
- `/speckit:clarify` — reopen a spec later.
- `/factory run` — the automated, GitHub-issue-driven pipeline.
- [AGENTS.md](../../AGENTS.md) — context on the two workflows.
