@AGENTS.md

## Claude Code–specific notes

### Automated factory agents

The repo's automated, GitHub-issue-driven spec-driven pipeline lives under `.claude/agents/`:

- **intake.md** — reads an issue, decides ACCEPT/NEEDS-INFO/REJECT, rates risk.
- **spec-writer.md** — turns an accepted issue into `spec.md` with testable acceptance criteria.
- **builder.md** — implements a spec, commits, pushes, opens a draft PR, writes `build.md`.
- **reviewer-code.md, reviewer-security.md, reviewer-ux.md, reviewer-ui.md** — parallel code/security/UX/UI review.
- **approver.md** — APPROVE (merge) or ESCALATE (needs human review).

Trigger with `/factory run`.

### Interactive SDD commands

For designing a feature with Claude before code is touched or before an issue exists:

- `/speckit:constitution` — bootstrap or amend project principles (`.specify/memory/constitution.md`).
- `/speckit:specify` — turn a feature idea into a spec (`specs/<NNN>-<slug>/spec.md`), with clarifying questions and principle checks.
- `/speckit:clarify` — reopen an existing spec to resolve specific open questions.

**When to use which:**
- Use `/speckit:specify` (or `/factory run` if an issue already exists and is scoped) for any non-trivial feature work.
- Use Claude Code's built-in Plan Mode directly for small/ad hoc changes that need no written spec.
- When `/speckit:specify` finishes, either hand the spec to Plan Mode for direct implementation, or file a GitHub issue labeled `factory` to run the automated pipeline against it.

**Key rule:** These two flows (`/factory run` and `/speckit:*`) never write into each other's directories (`factory/jobs/` vs. `specs/`).

### Project principles

Read [.specify/memory/constitution.md](.specify/memory/constitution.md).
