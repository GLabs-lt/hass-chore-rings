"""Tests for the decision records and scripts/decisions.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "decisions_script", ROOT / "scripts" / "decisions.py"
)
assert _spec and _spec.loader
decisions = importlib.util.module_from_spec(_spec)
sys.modules["decisions_script"] = decisions
_spec.loader.exec_module(decisions)


def _write(directory: Path, name: str, header: str, title: str) -> None:
    decision_id = name[:5]
    (directory / name).write_text(
        f"---\n{header}\n---\n\n# {decision_id}: {title}\n\n## Decision\n\nText.\n",
        encoding="utf-8",
    )


def test_repository_decisions_are_valid() -> None:
    """Every decision file in docs/decisions passes the checks."""
    assert decisions.check() == []
    ids = [d.id for d in decisions.load()]
    assert ids[0] == "D-001"
    assert len(ids) == len(set(ids))


def test_parse_and_filter(tmp_path: Path) -> None:
    """Header fields are parsed, including inline lists, null and comments."""
    _write(
        tmp_path,
        "D-001-ring-colours.md",
        "id: D-001\ntitle: Ring colours\nstatus: accepted  # in force\n"
        "date: 2026-11-29\ntags: [cards, 'ux']\nsupersedes: []\nsuperseded_by: null",
        "Ring colours",
    )
    (d,) = decisions.load(tmp_path)
    assert d.tags == ["cards", "ux"]
    assert d.status == "accepted"
    assert d.supersedes == []
    assert d.superseded_by is None
    assert d.matches("accepted", "cards")
    assert not d.matches("proposed", None)
    assert not d.matches(None, "notifications")
    assert decisions.next_id([d]) == "D-002"


def test_check_finds_problems(tmp_path: Path) -> None:
    """Broken links, bad status and mismatched names are reported."""
    _write(
        tmp_path,
        "D-001-old.md",
        "id: D-001\ntitle: Old\nstatus: superseded\ndate: 2026-11-29\n"
        "tags: []\nsupersedes: []\nsuperseded_by: D-009",
        "Old",
    )
    _write(
        tmp_path,
        "D-002-new.md",
        "id: D-003\ntitle: New\nstatus: done\ndate: 29 Nov\ntags: []",
        "New",
    )
    (tmp_path / "D-004-broken.md").write_text("no header\n", encoding="utf-8")
    problems = "\n".join(decisions.check(tmp_path))
    assert "superseded_by D-009 not found" in problems
    assert "does not match the file name" in problems
    assert "status must be one of" in problems
    assert "date must be YYYY-MM-DD" in problems
    assert "missing front matter" in problems


def test_new_and_supersede(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """`new` creates the next file and `supersede` links both ways."""
    folder = tmp_path / "docs" / "decisions"
    folder.mkdir(parents=True)
    monkeypatch.setattr(decisions, "DECISIONS_DIR", folder)
    _write(
        folder,
        "D-001-quiet-hours.md",
        "id: D-001\ntitle: Quiet hours\nstatus: accepted\ndate: 2026-11-29\n"
        "tags: [notifications]\nsupersedes: []\nsuperseded_by: null",
        "Quiet hours",
    )
    assert (
        decisions.main(["new", "Quiet hours, again!", "--tags", "notifications"]) == 0
    )
    assert "D-002-quiet-hours-again.md" in capsys.readouterr().out
    assert decisions.main(["supersede", "D-001", "D-002"]) == 0
    old, new = decisions.load(folder)
    assert (old.status, old.superseded_by) == ("superseded", "D-002")
    assert new.supersedes == ["D-001"]
    assert new.tags == ["notifications"]
    assert decisions.check(folder) == []

    capsys.readouterr()
    assert decisions.main(["list", "--status", "superseded"]) == 0
    assert capsys.readouterr().out.startswith("D-001")
    assert decisions.main(["search", "AGAIN"]) == 0
    assert capsys.readouterr().out.startswith("D-002")
