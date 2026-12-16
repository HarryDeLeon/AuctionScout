# Specs directory

This directory contains human-designed feature specifications created with `/speckit:specify` before code is touched or before a GitHub issue is filed.

## Naming convention

Each spec is a directory named `<NNN>-<slug>` where:
- `<NNN>` is a zero-padded incrementing number (001, 002, 003, etc.)
- `<slug>` is a kebab-case short title (e.g., `001-google-lens-rate-limit`, `002-add-ocr-fallback`)

Each directory contains `spec.md` (the full specification) and may include supporting files (fixtures, diagrams, examples).

## Relationship to `factory/jobs/`

**Different directories, different workflows:**

- **`specs/`** — Committed project history. Human-designed specs *before* code is touched or *before* a GitHub issue exists.
- **`factory/jobs/`** — Gitignored runtime state. Automated, GitHub-issue-driven pipeline output (spec.md, build.md, review files, decision.md).

The two flows never write into each other's directories.

**How to use both:**

1. **Interactive design first:** Use `/speckit:specify` to design a feature, writing `specs/<NNN>-<slug>/spec.md`.
2. **Choose your next step:**
   - **Option A — Direct implementation:** Hand the spec to Claude Code's Plan Mode and implement directly.
   - **Option B — Automated pipeline:** Summarize the spec into a GitHub issue labeled `factory`, then use `/factory run` to run the automated build pipeline. The issue becomes `factory/jobs/<job-id>/` state, and the factory's agents read the GitHub issue (not the `specs/` directory) as their input.

## Template

Each spec follows the template in [.specify/templates/spec-template.md](./.specify/templates/spec-template.md).

Sections:
- **Summary** — 3–5 bullets: what and why.
- **Background / Problem** — Why this is needed now.
- **Primary scenario** — Walkthrough of the main user flow.
- **Requirements** — Numbered FR-NN list.
- **Key entities / code touched** — Real paths affected.
- **Out of scope** — What to NOT do.
- **Test plan** — Tests and manual verification.
- **Assumptions** — Ambiguous decisions with reasons.
- **Acceptance criteria** — Observable behaviors and how to verify them.

## Writing a new spec

```bash
# In Claude Code, type:
/speckit:specify

# Answer the prompts. The command will:
# 1. Ask clarifying questions.
# 2. Check the draft against the project constitution (.specify/memory/constitution.md).
# 3. Determine the next <NNN>.
# 4. Write specs/<NNN>-<slug>/spec.md.
# 5. Print handoff options (Plan Mode vs. file a GitHub issue).
```

## Project principles

All specs are checked against [.specify/memory/constitution.md](./.specify/memory/constitution.md) for conflicts with the 8 non-negotiable principles.

For example:
- Principle 1 (adapter/source plugin pattern) — Any new auction site or price source must use the plugin pattern.
- Principle 2 (deterministic logic) — Scoring and valuation must be offline-testable.
- Principle 4 (one dependency manifest) — Can't introduce new dependency manifests or hand-edit legacy ones.

---

For the full project context, see [AGENTS.md](../AGENTS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), and [PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md).
