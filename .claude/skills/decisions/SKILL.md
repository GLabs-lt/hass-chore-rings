---
name: decisions
description: Look up, record or supersede Chore Rings product and technical decisions, one file each in docs/decisions/. Use before proposing a design, when a choice is made or changed, or when asked "what did we decide about…".
---

# Decisions

Every decision is its own file, `docs/decisions/D-NNN-short-slug.md`, with a
YAML front matter header. The user docs in `docs/` describe the behaviour
that follows from the decisions; keep the two consistent. The format is in
`docs/decisions/README.md`.

```yaml
---
id: D-015
title: Short title
status: accepted        # proposed | open | accepted | superseded | rejected
date: 2026-11-29
tags: [cards, notifications]
supersedes: []
superseded_by: null
---
```

## Looking up a decision

Search with commands, not by reading every file:

```bash
python scripts/decisions.py search "long-press"            # title and text
python scripts/decisions.py list --tag notifications        # by tag
python scripts/decisions.py list --status accepted
python scripts/decisions.py list --status open              # also: proposed
python scripts/decisions.py show D-003
rg -il 'grace period' docs/decisions                        # synonyms, full text
rg -l '^tags:.*\bcards\b' docs/decisions
```

1. Search for the topic and its synonyms; then check the docs page it affects.
2. Answer with the id, e.g. "D-003: long-press completes". Only `accepted`
   decisions are in force; say so if the match is `proposed`, `open` or
   `superseded` (and follow `superseded_by`).
3. If nothing is recorded, say so and treat it as open. Don't present a guess
   as a decision.

## Before proposing or implementing a design

- Check first. Follow accepted decisions; don't reopen one unless the user
  asks or the task can't be done without changing it. In that case, say
  which decision is in the way and propose a superseding decision instead of
  silently diverging.

## Recording a new decision

Record a decision only when the user (or the maintainer in a review) has made
it. Your own proposals get `status: proposed`; an unanswered question gets
`status: open`.

1. Create the file; never append to an existing one:

   ```bash
   python scripts/decisions.py new "Short title" --tags cards,form
   # --status proposed | open for proposals and questions
   ```

   It takes the next free id, writes `docs/decisions/D-NNN-slug.md` with the
   header and a template, and prints the path.
2. Fill in the sections: **Decision** (one or two sentences, concrete enough
   to implement), **Why** (if given; delete the section if not), **Affects**
   (docs pages, modules or cards it touches). Pick tags already in use where
   they fit (`python scripts/decisions.py list` shows them).
3. If it answers an `open` or `proposed` file, either flip that file's
   `status` to `accepted` (or `rejected`) and update its text and `date`, or,
   if the answer differs from the proposal, mark it superseded (below).
4. Update the docs page the decision affects so it agrees.
5. Run `python scripts/decisions.py check` (pytest runs it too).
6. Mention the id in the commit message, e.g. `Record D-015: quiet hours default`.

## Changing a decision

Never rewrite an accepted decision. Create a new one, then link both headers:

```bash
python scripts/decisions.py new "New title" --tags ...
python scripts/decisions.py supersede D-005 D-015   # old, new
```

This sets the old file's `status: superseded` and `superseded_by: D-015` and
adds D-005 to the new file's `supersedes`. Say "Supersedes D-005" in the new
decision's text, then update the docs.

## Rules

- Never name or compare to any other reminder/chore app in a decision (D-009).
- Dates are ISO (`YYYY-MM-DD`).
- One decision per file; keep it short. Detail belongs in the docs.
