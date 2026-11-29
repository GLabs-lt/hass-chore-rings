# Decision log

Product and technical decisions for Chore Rings. Newest at the bottom. Each
entry is final until a later entry supersedes it; don't edit old entries
except to mark them superseded.

Format: `D-NNN · date · title`, then **Decision**, **Why** (if known), and
**Affects** (spec sections or code).

---

### D-001 · 2026-11-29 · Name and identifiers
**Decision:** Display name "Chore Rings", domain `chore_rings`, repo `hass-chore-rings`, cards `chore-rings-*`.
**Affects:** manifest.json, hacs.json, all entity and action ids.

### D-002 · 2026-11-29 · One household, one device
**Decision:** One shared household list and one "Chore Rings" device holding every entity. No per-chore or per-area devices. Multiple households are not supported.
**Affects:** spec "Home Assistant entities", config flow (`single_config_entry`).

### D-003 · 2026-11-29 · Completing from a card
**Decision:** Long-press completes a chore; a mini menu then offers Undo, Snooze, Skip, Details. Tap opens details.
**Why:** A stray tap must never complete anything.
**Affects:** spec "Dashboard cards", all ring cards.

### D-004 · 2026-11-29 · To-do list contents
**Decision:** `todo.chore_rings` lists all chores; dashboards filter them or show hand-picked chores.
**Affects:** todo.py, cards.

### D-005 · 2026-11-29 · Grace period is per chore
**Decision:** Grace period is set on each chore, not globally.
**Affects:** models, status logic.

### D-006 · 2026-11-29 · History in long-term statistics
**Decision:** Completion history is written to HA recorder external statistics (`chore_rings:<chore_id>_<stat>`); the store keeps only the last 500 completions per chore.
**Affects:** store.py, statistics, `get_history`.

### D-007 · 2026-11-29 · Two chore types
**Decision:** Interval (start, due after N units, repeats, repeating from last completion or fixed interval) and End date (starts, ends). Both have grace period and notifications. Calendar rules and sensor-based repeats are deferred.
**Affects:** models.py, scheduler.py, chore form.

### D-008 · 2026-11-29 · Studying other HACS projects
**Decision:** Not a blocker for starting work.

### D-009 · 2026-11-29 · No references to other apps
**Decision:** The project never names or compares itself to any other reminder/chore app, in any file, UI text, commit, PR or release note.

### D-010 · 2026-11-29 · Card bundle ships in a release zip
**Decision:** The built card bundle is not committed. A release workflow builds it and attaches `chore_rings.zip` to each GitHub release; HACS installs that zip (`zip_release` in hacs.json).
**Why:** Keeps generated code out of git. Installs from a branch rather than a release have no cards.
**Affects:** .gitignore, .github/workflows/release.yml, hacs.json, docs/development.md.

### D-011 · 2026-11-29 · Simple chore form
**Decision:** The add/edit form shows name, an emoji picked from a list, with a box to type or paste any other emoji, a visible Repeats checkbox with "Every N units" (or "Due by" a date when it doesn't repeat) and the area. Everything else sits under "More options". Repeats on makes an Interval chore; off makes an End date chore, so D-007's two types stay but the form no longer asks for a type.
**Why:** Feedback on v0.5.0: the UI took learning; the emoji was free text and Repeats was hidden.
**Affects:** spec "Dashboard cards" (Add button), form.ts, emoji.ts, emoji-picker.ts.

### D-012 · 2026-11-29 · Icon and logo ship in the integration
**Decision:** The icon is a green progress ring with a check mark, with a "Chore Rings" wordmark beside it for the logo. The PNGs (light, `dark_` and `@2x`) live in `custom_components/chore_rings/brand/` and are built by `brand-src/build.py`; no `home-assistant/brands` submission for now.
**Why:** Home Assistant showed "icon not found"; local brand images work from Home Assistant 2026.3 and need no outside review. The design was picked from three concepts.
**Affects:** custom_components/chore_rings/brand/, brand-src/, README, docs/development.md, validate.yml.

---

## Open questions

- Confirm no other project uses the name "Chore Rings" before the first release.
- Proposed (awaiting review): setup asks only for the household name and optional starter packs; ring thresholds, quiet hours and notification targets start from defaults and are changed in an options menu (Household, Ring colours, Notifications). The spec's "Config flow (setup)" describes this proposal.
