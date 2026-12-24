"""Cut the figures of the page from the painted poses.

    python tools/make_figures.py <art> [character ...]

<art> holds <character>/<pose>.png on a clear ground. The poses of one set are painted on one canvas, on the
same lines for all seven characters and around its middle. They are cut at one scale, so that heads are of one
size everywhere, and evenly to both sides, so that nobody steps aside when waving.
Writes persona_agent/static/figures/<character>/<pose>.webp at twice the size the page shows.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

FIGURES = Path(__file__).resolve().parents[1] / "persona_agent" / "static" / "figures"
CHARACTERS = ("deepseek", "chatgpt", "claude", "warm-listener", "bookworm", "gamer", "dry-wit")
# Each set with its height in pixels, and whether all characters share its width too.
SETS = (
    (("rest", "blink", "talk", "wave1", "wave2"), 640, False),
    (("peek", "peek_blink", "peek_talk", "peek_look"), 400, True),
    (("asleep",), 380, True),
)
QUALITY = 80

Box = tuple[int, int, int, int]


def union(boxes: list[Box]) -> Box:
    lefts, tops, rights, bottoms = zip(*boxes)
    return min(lefts), min(tops), max(rights), max(bottoms)


def extent(path: Path) -> Box:
    """What is painted, as wide to the left of the canvas's middle as to the right."""
    with Image.open(path) as image:
        left, top, right, bottom = image.convert("RGBA").getchannel("A").point(lambda a: 255 * (a > 24)).getbbox()
        half = max(image.width // 2 - left, right - image.width // 2)
        return image.width // 2 - half, top, image.width // 2 + half, bottom


def cut(image: Image.Image, box: Box, size: tuple[int, int]) -> Image.Image:
    """Scaled with its colours spread under the clear part, so that no edge turns grey."""
    image = image.crop(box)
    ground = Image.new("RGB", image.size, "white")
    ground.paste(image, (0, 0), image)
    small = ground.resize(size, Image.LANCZOS)
    small.putalpha(image.getchannel("A").resize(size, Image.LANCZOS))
    return small


def main() -> None:
    art, wanted = Path(sys.argv[1]), sys.argv[2:] or CHARACTERS
    for character in wanted:
        (FIGURES / character).mkdir(parents=True, exist_ok=True)
        for old in (FIGURES / character).glob("*.webp"):
            old.unlink()
    for poses, height, one_width in SETS:
        paintings = {(who, pose): art / who / f"{pose}.png" for who in CHARACTERS for pose in poses}
        boxes = {key: extent(path) for key, path in paintings.items() if path.is_file()}
        if not boxes:
            continue
        whole = union(list(boxes.values()))
        scale = height / (whole[3] - whole[1])
        for (who, pose), path in paintings.items():
            if who not in wanted or (who, pose) not in boxes:
                continue
            left, _, right, _ = whole if one_width else union([box for (one, _), box in boxes.items() if one == who])
            size = round((right - left) * scale), height
            cut(Image.open(path).convert("RGBA"), (left, whole[1], right, whole[3]), size).save(
                FIGURES / who / f"{pose}.webp", quality=QUALITY, method=6)
    for who in wanted:
        files = sorted((FIGURES / who).glob("*.webp"))
        print(f"{who}: {sum(f.stat().st_size for f in files) // 1024} KB: " + ", ".join(f.stem for f in files), flush=True)


if __name__ == "__main__":
    main()
