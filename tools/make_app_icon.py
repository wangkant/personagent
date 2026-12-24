"""Draw the app icon: the page's speech-bubble mark on a blue tile.

    python tools/make_app_icon.py

Writes persona_agent/static/app.ico (Windows) and app.png (GTK and Qt).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

STATIC = Path(__file__).resolve().parents[1] / "persona_agent" / "static"
BLUE, PAPER = (42, 65, 196, 255), (255, 255, 255, 255)
CANVAS = 1024
# The mark is drawn in the favicon's 24-unit box, centred on the tile.
CENTRE = (12.0, 12.2)
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def draw(size: int) -> Image.Image:
    # The notification area and the title bar: a larger mark, so each eye keeps its pixels.
    unit = CANVAS * (0.90 if size <= 24 else 0.70) / 24

    def at(x: float, y: float) -> tuple[float, float]:
        return (CANVAS / 2 + (x - CENTRE[0]) * unit, CANVAS / 2 + (y - CENTRE[1]) * unit)

    def box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
        return [*at(x0, y0), *at(x1, y1)]

    image = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle([0, 0, CANVAS - 1, CANVAS - 1], radius=CANVAS * 0.225, fill=BLUE)
    pen.rounded_rectangle(box(3, 3.5, 21, 17.5), radius=5.5 * unit, fill=PAPER)
    pen.polygon([at(11.4, 17.2), at(6.6, 21.0), at(5.7, 20.5), at(5.7, 15.5)], fill=PAPER)
    for left in (8.6, 13.4):
        pen.rounded_rectangle(box(left, 8.6, left + 2, 12.0), radius=unit, fill=BLUE)
    return image.resize((size, size), Image.LANCZOS)


def main() -> None:
    *small, large = [draw(size) for size in ICO_SIZES]
    large.save(STATIC / "app.png", optimize=True)
    large.save(STATIC / "app.ico", sizes=[(size, size) for size in ICO_SIZES], append_images=small)


if __name__ == "__main__":
    main()
