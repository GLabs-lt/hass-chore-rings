"""Check the brand images Home Assistant shows for the integration."""

from __future__ import annotations

from pathlib import Path
import struct

import pytest

BRAND = Path(__file__).parent.parent / "custom_components" / "chore_rings" / "brand"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _png_size(path: Path) -> tuple[int, int, int]:
    """Return width, height and colour type from a PNG header."""
    header = path.read_bytes()[:26]
    assert header[:8] == PNG_SIGNATURE, f"{path.name} is not a PNG"
    width, height, _depth, colour_type = struct.unpack(">IIBB", header[16:26])
    return width, height, colour_type


@pytest.mark.parametrize("prefix", ["", "dark_"])
@pytest.mark.parametrize(("suffix", "size"), [("", 256), ("@2x", 512)])
def test_icon_is_square(prefix: str, suffix: str, size: int) -> None:
    width, height, colour_type = _png_size(BRAND / f"{prefix}icon{suffix}.png")
    assert (width, height) == (size, size)
    assert colour_type == 6  # RGBA, so the background is transparent


@pytest.mark.parametrize("prefix", ["", "dark_"])
@pytest.mark.parametrize(("suffix", "low", "high"), [("", 128, 256), ("@2x", 256, 512)])
def test_logo_shortest_side(prefix: str, suffix: str, low: int, high: int) -> None:
    width, height, colour_type = _png_size(BRAND / f"{prefix}logo{suffix}.png")
    assert low <= min(width, height) <= high
    assert width > height  # a landscape logo with the wordmark
    assert colour_type == 6
