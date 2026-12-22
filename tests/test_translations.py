"""Tests that the text files stay in step with each other and the code."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "chore_rings"
FRONTEND = Path(__file__).parent.parent / "frontend-src"


def flatten(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Return nested texts as {"a.b.c": text}."""
    out: dict[str, str] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out |= flatten(value, f"{prefix}{key}.")
        else:
            out[f"{prefix}{key}"] = value
    return out


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_english_mirrors_strings() -> None:
    strings = flatten(load(INTEGRATION / "strings.json"))
    english = flatten(load(INTEGRATION / "translations" / "en.json"))
    assert strings.keys() == english.keys()
    # "[%key:...%]" points at one of Home Assistant's own texts.
    different = [
        key
        for key, text in strings.items()
        if not text.startswith("[%key:") and english[key] != text
    ]
    assert different == []


def test_versions_match() -> None:
    package = load(FRONTEND / "package.json")
    assert package["version"] == load(INTEGRATION / "manifest.json")["version"]
