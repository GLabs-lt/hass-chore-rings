#!/usr/bin/env python3
"""List, search, create and check Chore Rings decision records.

Each decision is one Markdown file in docs/decisions/, named
``D-NNN-short-slug.md``, with a YAML front matter header::

    ---
    id: D-015
    title: Short title
    status: accepted        # proposed | open | accepted | superseded | rejected
    date: 2026-11-29
    tags: [cards, notifications]
    supersedes: []          # ids this decision replaces
    superseded_by: null     # id of the decision that replaced this one
    ---

Usage::

    python scripts/decisions.py list [--status S] [--tag T]
    python scripts/decisions.py search TEXT [--status S] [--tag T]
    python scripts/decisions.py show D-003
    python scripts/decisions.py next
    python scripts/decisions.py new "Title" [--tags a,b] [--status proposed]
    python scripts/decisions.py supersede D-003 D-015
    python scripts/decisions.py check

Standard library only, so it runs without the dev requirements.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import re
import sys

DECISIONS_DIR = Path(__file__).resolve().parent.parent / "docs" / "decisions"
STATUSES = ("proposed", "open", "accepted", "superseded", "rejected")
FIELDS = ("id", "title", "status", "date", "tags", "supersedes", "superseded_by")
ID_RE = re.compile(r"^D-\d{3}$")
FILE_RE = re.compile(r"^(D-\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")


@dataclass
class Decision:
    """One decision record: its header fields, body and file."""

    path: Path
    id: str
    title: str
    status: str
    date: str
    tags: list[str] = field(default_factory=list)
    supersedes: list[str] = field(default_factory=list)
    superseded_by: str | None = None
    body: str = ""

    def matches(self, status: str | None, tag: str | None) -> bool:
        """Return True if the decision has the status and tag (when given)."""
        if status and self.status != status:
            return False
        return not tag or tag in self.tags


def _value(raw: str) -> str | list[str] | None:
    """Parse a front matter value: a scalar, ``null`` or an inline list."""
    raw = raw.strip()
    if raw in ("", "null", "~"):
        return None
    if raw.startswith("[") and raw.endswith("]"):
        return [
            item.strip().strip("'\"") for item in raw[1:-1].split(",") if item.strip()
        ]
    return raw.strip("'\"")


def parse(path: Path) -> Decision:
    """Read a decision file; raise ValueError if its header is malformed."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name}: missing front matter")
    try:
        header, body = text[4:].split("\n---\n", 1)
    except ValueError:
        raise ValueError(f"{path.name}: front matter is not closed") from None
    data: dict[str, str | list[str] | None] = {}
    for line in header.splitlines():
        line = line.split(" #", 1)[0].rstrip()
        if not line:
            continue
        key, sep, raw = line.partition(":")
        if not sep:
            raise ValueError(f"{path.name}: bad header line {line!r}")
        data[key.strip()] = _value(raw)
    missing = [key for key in ("id", "title", "status", "date") if not data.get(key)]
    if missing:
        raise ValueError(f"{path.name}: missing {', '.join(missing)}")

    def as_list(key: str) -> list[str]:
        value = data.get(key)
        if value is None:
            return []
        return value if isinstance(value, list) else [value]

    superseded_by = data.get("superseded_by")
    return Decision(
        path=path,
        id=str(data["id"]),
        title=str(data["title"]),
        status=str(data["status"]),
        date=str(data["date"]),
        tags=as_list("tags"),
        supersedes=as_list("supersedes"),
        superseded_by=str(superseded_by) if superseded_by else None,
        body=body.strip(),
    )


def load(directory: Path | None = None) -> list[Decision]:
    """Return every decision in the folder, ordered by id."""
    directory = directory or DECISIONS_DIR
    return sorted(
        (parse(path) for path in directory.glob("D-*.md")), key=lambda d: d.id
    )


def check(directory: Path | None = None) -> list[str]:
    """Return a list of problems with the decision records (empty when fine)."""
    directory = directory or DECISIONS_DIR
    problems: list[str] = []
    decisions: list[Decision] = []
    for path in sorted(directory.glob("D-*.md")):
        try:
            decisions.append(parse(path))
        except ValueError as err:
            problems.append(str(err))
    by_id: dict[str, Decision] = {}
    for d in decisions:
        name = d.path.name
        match = FILE_RE.match(name)
        if not match:
            problems.append(f"{name}: file name must be D-NNN-short-slug.md")
        elif match.group(1) != d.id:
            problems.append(f"{name}: id {d.id} does not match the file name")
        if not ID_RE.match(d.id):
            problems.append(f"{name}: id must look like D-001")
        if d.id in by_id:
            problems.append(f"{name}: duplicate id {d.id}")
        by_id[d.id] = d
        if d.status not in STATUSES:
            problems.append(f"{name}: status must be one of {', '.join(STATUSES)}")
        try:
            date.fromisoformat(d.date)
        except ValueError:
            problems.append(f"{name}: date must be YYYY-MM-DD")
        if not d.body.startswith(f"# {d.id}: {d.title}"):
            problems.append(f"{name}: body must start with '# {d.id}: {d.title}'")
    for d in decisions:
        name = d.path.name
        if d.status == "superseded" and not d.superseded_by:
            problems.append(f"{name}: superseded but superseded_by is empty")
        if d.superseded_by:
            newer = by_id.get(d.superseded_by)
            if newer is None:
                problems.append(f"{name}: superseded_by {d.superseded_by} not found")
            elif d.id not in newer.supersedes:
                problems.append(
                    f"{name}: {newer.id} does not list {d.id} under supersedes"
                )
            if d.status != "superseded":
                problems.append(f"{name}: has superseded_by but status {d.status}")
        for old in d.supersedes:
            older = by_id.get(old)
            if older is None:
                problems.append(f"{name}: supersedes {old}, which is not found")
            elif older.superseded_by != d.id:
                problems.append(f"{name}: {old} does not point back with superseded_by")
    return problems


def next_id(decisions: list[Decision]) -> str:
    """Return the next free decision id."""
    highest = max((int(d.id[2:]) for d in decisions), default=0)
    return f"D-{highest + 1:03d}"


def slugify(title: str) -> str:
    """Turn a title into a short file-name slug."""
    words = re.findall(r"[a-z0-9]+", title.lower())
    return "-".join(words[:6]) or "decision"


def _print_rows(decisions: list[Decision]) -> None:
    for d in decisions:
        tags = ", ".join(d.tags)
        print(f"{d.id}  {d.status:<10}  {d.date}  {d.title}  [{tags}]")


def _set_header(path: Path, key: str, value: str) -> None:
    text = path.read_text(encoding="utf-8")
    text, count = re.subn(
        rf"^{key}:.*$", f"{key}: {value}", text, count=1, flags=re.MULTILINE
    )
    if not count:
        raise SystemExit(f"{path.name}: no {key} line in the header")
    path.write_text(text, encoding="utf-8")


def _find(decisions: list[Decision], decision_id: str) -> Decision:
    for d in decisions:
        if d.id == decision_id.upper():
            return d
    raise SystemExit(f"No decision {decision_id}")


def main(argv: list[str] | None = None) -> int:
    """Run the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)

    filters = argparse.ArgumentParser(add_help=False)
    filters.add_argument("--status", choices=STATUSES)
    filters.add_argument("--tag")

    sub.add_parser("list", parents=[filters], help="list decisions")
    search = sub.add_parser("search", parents=[filters], help="search title and text")
    search.add_argument("text")
    show = sub.add_parser("show", help="print one decision")
    show.add_argument("id")
    sub.add_parser("next", help="print the next free id")
    new = sub.add_parser("new", help="create a decision file")
    new.add_argument("title")
    new.add_argument("--tags", default="")
    new.add_argument("--status", choices=STATUSES, default="accepted")
    supersede = sub.add_parser("supersede", help="mark OLD as superseded by NEW")
    supersede.add_argument("old")
    supersede.add_argument("new")
    sub.add_parser("check", help="validate every decision file")

    args = parser.parse_args(argv)
    if args.command == "check":
        problems = check()
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            return 1
        print(f"{len(load())} decisions OK")
        return 0
    decisions = load()

    if args.command == "list":
        _print_rows([d for d in decisions if d.matches(args.status, args.tag)])
    elif args.command == "search":
        needle = args.text.lower()
        _print_rows(
            [
                d
                for d in decisions
                if d.matches(args.status, args.tag)
                and (needle in d.title.lower() or needle in d.body.lower())
            ]
        )
    elif args.command == "show":
        print(_find(decisions, args.id).path.read_text(encoding="utf-8"), end="")
    elif args.command == "next":
        print(next_id(decisions))
    elif args.command == "new":
        decision_id = next_id(decisions)
        tags = ", ".join(t.strip() for t in args.tags.split(",") if t.strip())
        heading = "Proposal" if args.status == "proposed" else "Decision"
        if args.status == "open":
            heading = "Question"
        path = DECISIONS_DIR / f"{decision_id}-{slugify(args.title)}.md"
        path.write_text(
            "---\n"
            f"id: {decision_id}\n"
            f"title: {args.title}\n"
            f"status: {args.status}\n"
            f"date: {date.today().isoformat()}\n"
            f"tags: [{tags}]\n"
            "supersedes: []\n"
            "superseded_by: null\n"
            "---\n\n"
            f"# {decision_id}: {args.title}\n\n"
            f"## {heading}\n\nTODO\n\n"
            "## Why\n\nTODO\n\n"
            "## Affects\n\nTODO\n",
            encoding="utf-8",
        )
        print(path.relative_to(DECISIONS_DIR.parent.parent))
    elif args.command == "supersede":
        old, new_d = _find(decisions, args.old), _find(decisions, args.new)
        _set_header(old.path, "status", "superseded")
        _set_header(old.path, "superseded_by", new_d.id)
        listed = sorted({*new_d.supersedes, old.id})
        _set_header(new_d.path, "supersedes", f"[{', '.join(listed)}]")
        print(f"{old.id} is now superseded by {new_d.id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
