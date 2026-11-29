# Decisions

Product and technical decisions for Chore Rings, one file each:
`D-NNN-short-slug.md`. A decision stays in force until a later one supersedes
it; old files are never rewritten, only marked superseded.

## Header

Every file starts with YAML front matter:

```yaml
---
id: D-015
title: Short title
status: accepted        # proposed | open | accepted | superseded | rejected
date: 2026-11-29        # when it was decided (or raised, for open/proposed)
tags: [cards, notifications]
supersedes: []          # ids this decision replaces
superseded_by: null     # id of the decision that replaced this one
---
```

Then a `# D-015: Short title` heading and sections: **Decision** (or
**Proposal** / **Question**), **Why** if known, and **Affects** (docs pages,
modules or cards it touches).

| Status | Meaning |
|---|---|
| `accepted` | Decided and in force |
| `proposed` | Suggested, waiting for the maintainer |
| `open` | A question with no answer yet |
| `superseded` | Replaced; see `superseded_by` |
| `rejected` | Considered and turned down |

## Finding decisions

```bash
python scripts/decisions.py list                       # everything
python scripts/decisions.py list --status accepted --tag cards
python scripts/decisions.py search "long-press"        # title and text
python scripts/decisions.py show D-003
python scripts/decisions.py next                       # next free id
python scripts/decisions.py check                      # validate headers and links
```

Or plain `rg` on the headers:

```bash
rg -l '^status: (open|proposed)' docs/decisions        # waiting for an answer
rg -l '^tags:.*\bnotifications\b' docs/decisions       # by tag
rg -i 'grace period' docs/decisions                    # full text
```

## Adding and superseding

```bash
python scripts/decisions.py new "Quiet hours default" --tags notifications
python scripts/decisions.py supersede D-005 D-015      # links both headers
```

`new` writes the file with the next id and a template to fill in. `pytest`
runs `check`, so a broken header or link fails CI.
