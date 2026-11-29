"""Build the Chore Rings brand images (icon and logo, light and dark).

The SVG sources are written next to this script and rendered to PNG in
``custom_components/chore_rings/brand/``, where Home Assistant 2026.3 and newer
picks them up. Run from the repository root:

    pip install -r brand-src/requirements.txt
    python brand-src/build.py
"""

from __future__ import annotations

import io
import math
from pathlib import Path
import re

import cairosvg
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE.parent / "custom_components" / "chore_rings" / "brand"

# Icon geometry, in a 256 x 256 box. The ring touches the edges so the icon is
# trimmed, as brand images should be.
SIZE = 256
RING_WIDTH = 36
RING_RADIUS = (SIZE - RING_WIDTH) / 2
PROGRESS = 0.72
CHECK = "M84 132 L114 162 L174 100"
CHECK_WIDTH = 28

# Wordmark: cap height as a share of the icon height, and the gap between them.
CAP_SHARE = 0.42
GAP = 48

THEMES = {
    "": {"ring": "#43a047", "track": "#e0e0e0", "text": "#212121"},
    "dark_": {"ring": "#4caf50", "track": "#3c3c3c", "text": "#e1e1e1"},
}

# (name, height at 1x). Each gets an @2x copy at double the size.
ICON_HEIGHT = 256
LOGO_HEIGHT = 128


def icon_body(theme: dict[str, str]) -> str:
    """Return the SVG elements of the ring-and-check icon."""
    c = SIZE / 2
    circumference = 2 * math.pi * RING_RADIUS
    arc = circumference * PROGRESS
    ring = (
        f'fill="none" stroke-width="{RING_WIDTH}" cx="{c:g}" cy="{c:g}" '
        f'r="{RING_RADIUS:g}"'
    )
    return (
        f'  <circle {ring} stroke="{theme["track"]}"/>\n'
        f'  <circle {ring} stroke="{theme["ring"]}" stroke-linecap="round" '
        f'stroke-dasharray="{arc:.1f} {circumference:.1f}" '
        f'transform="rotate(-90 {c:g} {c:g})"/>\n'
        f'  <path d="{CHECK}" fill="none" stroke="{theme["ring"]}" '
        f'stroke-width="{CHECK_WIDTH}" stroke-linecap="round" '
        f'stroke-linejoin="round"/>\n'
    )


def icon_svg(theme: dict[str, str]) -> str:
    """Return the square icon as an SVG document."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}">\n'
        f"{icon_body(theme)}</svg>\n"
    )


def wordmark() -> tuple[str, tuple[float, float, float, float]]:
    """Return the wordmark path data and its font-unit bounds (x, y, w, h)."""
    source = (HERE / "wordmark.svg").read_text()
    view_box = re.search(r'viewBox="([^"]+)"', source)
    path = re.search(r'<path d="([^"]+)"', source)
    if view_box is None or path is None:
        raise ValueError("wordmark.svg needs a viewBox and one path")
    x, y, w, h = (float(v) for v in view_box.group(1).split())
    return path.group(1), (x, y, w, h)


def logo_svg(theme: dict[str, str]) -> str:
    """Return the icon followed by the "Chore Rings" wordmark as SVG."""
    path, (x, _y, w, _h) = wordmark()
    cap_height = 1490  # Inter cap height in font units (2048 per em)
    scale = SIZE * CAP_SHARE / cap_height
    baseline = SIZE / 2 + cap_height * scale / 2
    left = SIZE + GAP - x * scale
    width = math.ceil(SIZE + GAP + w * scale)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {SIZE}">\n'
        f"{icon_body(theme)}"
        f'  <path fill="{theme["text"]}" transform="translate({left:.2f} '
        f'{baseline:.2f}) scale({scale:.5f})" d="{path}"/>\n'
        "</svg>\n"
    )


def render(svg: str, height: int) -> Image.Image:
    """Render SVG text to a trimmed RGBA image of the given height."""
    png = cairosvg.svg2png(bytestring=svg.encode(), output_height=height)
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    bbox = image.getbbox()
    return image.crop(bbox) if bbox else image


def main() -> None:
    """Write the SVG sources and the PNG brand images."""
    OUT.mkdir(parents=True, exist_ok=True)
    for prefix, theme in THEMES.items():
        for kind, svg, height in (
            ("icon", icon_svg(theme), ICON_HEIGHT),
            ("logo", logo_svg(theme), LOGO_HEIGHT),
        ):
            (HERE / f"{prefix}{kind}.svg").write_text(svg)
            for suffix, scale in (("", 1), ("@2x", 2)):
                image = render(svg, height * scale)
                if kind == "icon" and image.width != image.height:
                    image = image.resize((height * scale, height * scale))
                name = f"{prefix}{kind}{suffix}.png"
                image.save(OUT / name, optimize=True)
                print(f"{name}: {image.width}x{image.height}")


if __name__ == "__main__":
    main()
