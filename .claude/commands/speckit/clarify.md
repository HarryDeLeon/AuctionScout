---
name: speckit:clarify
description: Reopen an existing spec to resolve specific open questions without rerunning the full /speckit:specify flow.
---

# /speckit:clarify

Revisit and refine an existing spec.

## What this does

1. Lists all existing specs in `specs/<NNN>-<slug>/` and asks which one you want to clarify.
2. Reads the spec and asks what specific section or question needs resolution.
3. Updates the spec in place with the new information.
4. Re-checks the updated spec against [.specify/memory/constitution.md](../../.specify/memory/constitution.md) if the clarification affects any principles.

## When to use

- **Ambiguous sections:** You realized the "Assumptions" or "Out of scope" section needs clarification.
- **After feedback:** Someone reviewed the spec and asked a specific question that needs answering.
- **Before handoff:** You want to tighten up a few details in the spec before handing it to Plan Mode or filing a GitHub issue.

## Example

```
/speckit:clarify

Lists:
- specs/001-google-lens-rate-limit/spec.md
- specs/002-ocr-fallback/spec.md

You: "001"

The command reads the spec and shows its current state, asking:
"What section needs clarification? (Summary, Requirements, Assumptions, etc.)"

You: "Assumptions"

The command shows the current Assumptions section and asks:
"What needs to be added or changed?"

You: "Add: 'Backoff timing is wall-clock independent (uses fixed delays, not system time).'"

Updated spec written. Re-checked against principles.

Output: "✅ Updated specs/001-google-lens-rate-limit/spec.md"
```

## When NOT to use

If you need to redesign the spec from scratch, re-run `/speckit:specify` instead. This command is for small, targeted clarifications, not major overhauls.

---

**See also:**
- [specs/](../../specs/) — existing specs.
- `/speckit:specify` — to design a new spec.
- [.specify/memory/constitution.md](../../.specify/memory/constitution.md) — principles checked during clarification.
