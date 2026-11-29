---
name: decisions
description: Look up, record or supersede Chore Rings product and technical decisions in docs/decisions.md. Use before proposing a design, when a choice is made or changed, or when asked "what did we decide about…".
---

# Decisions

`docs/decisions.md` is the project's decision log. `docs/spec.md` describes
the behaviour that follows from it. Keep the two consistent.

## Looking up a decision

1. Search `docs/decisions.md` for the topic (and synonyms), then the spec.
2. Answer with the decision id, e.g. "D-003: long-press completes".
3. If nothing is recorded, say so and treat it as open. Don't present a guess
   as a decision.

## Before proposing or implementing a design

- Check the log first. Follow recorded decisions; don't reopen one unless the
  user asks or the task can't be done without changing it. In that case, say
  which decision is in the way and propose a superseding entry instead of
  silently diverging.

## Recording a new decision

Record a decision only when the user (or the maintainer in a review) has made
it. Don't record your own proposals as decisions; list them under
"Open questions" instead.

1. Take the next id: highest `D-NNN` + 1.
2. Append above the "Open questions" section:

   ```markdown
   ### D-NNN · YYYY-MM-DD · Short title
   **Decision:** One or two sentences, concrete enough to implement.
   **Why:** The reason, if given.
   **Affects:** Spec sections, modules or cards it touches.
   ```

3. Remove the matching item from "Open questions", if any.
4. Update `docs/spec.md` so it agrees (the spec's "Decisions" table and the
   section the decision affects).
5. Mention the id in the commit message, e.g. `Record D-010: quiet hours default`.

## Changing a decision

Never rewrite an old entry. Add a new entry that says
`Supersedes D-NNN.` in its **Decision** line, and append
`_Superseded by D-MMM._` to the old entry's title line. Then update the spec.

## Rules

- Never name or compare to any other reminder/chore app in a decision (D-009).
- Dates are ISO (`YYYY-MM-DD`).
- Keep entries short; detail belongs in the spec.
