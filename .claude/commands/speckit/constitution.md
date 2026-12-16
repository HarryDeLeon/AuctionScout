---
name: speckit:constitution
description: Bootstrap or amend AuctionScout's project constitution (.specify/memory/constitution.md) — the 8 non-negotiable principles for all SDD work.
---

# /speckit:constitution

Manage the AuctionScout project constitution: the 8 non-negotiable principles that guide all feature design, whether in `/factory run` (automated) or `/speckit:specify` (interactive) workflows.

## What this does

1. Opens `.specify/memory/constitution.md` and reads the current 8 principles.
2. Asks what you'd like to do: add a new principle, amend an existing one, or review the current list.
3. Checks your proposed change for conflicts or duplications with existing principles.
4. Writes the updated constitution back to `.specify/memory/constitution.md`.

## When to use this

- **Initial setup:** Run once when the constitution is first bootstrapped (at repo initialization).
- **Principle changes:** When the team discovers a new non-negotiable pattern or needs to relax/strengthen an existing one.
- **Rare.** The constitution is long-lived. Changes are infrequent.

## Example

```
/speckit:constitution

You: "Add a new principle: all HTTP requests must have a timeout of 30 seconds."

The command:
1. Reads the current 8 principles from .specify/memory/constitution.md.
2. Checks if there's already a principle about request timeouts (there isn't).
3. Asks: "Is this a security/reliability issue (Principle 6 or related)?" or "Is this new?"
4. If new, asks: "Name and reason for this principle?"
5. Writes the updated constitution with the new principle.
```

## Implementation notes

This command is not autonomous — it's a conversational assistant for constitution management. The `/speckit:specify` command reads the constitution to validate drafts and will warn users if their designs violate principles.

The constitution lives at `.specify/memory/constitution.md` and is committed to the repo (never gitignored). It's a versioned artifact, like any other design document.

---

**See also:**
- [.specify/memory/constitution.md](../../.specify/memory/constitution.md) — the current constitution.
- `/speckit:specify` — uses the constitution to validate feature specs.
- [AGENTS.md](../../AGENTS.md) — context on the two SDD workflows (`/factory run` vs. `/speckit:*`).
