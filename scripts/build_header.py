"""Join frames from capture_frames.js into the animated header of the README.

Usage: python scripts/build_header.py <frame dir>
Needs Pillow with WebP support.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "lighthouse-storm.webp"
FPS = 12
BRIGHTNESS = 1.6  # 1.0 keeps the colours of lighthouse.html
GAMMA = 0.75  # below 1.0 lifts the dark sea, rocks and tower
MAX_MB = 8.5
BORDER = 18  # pixels taken by the frame on each side
FRAME_COLOUR, LINE_COLOUR = "#1B998B", "#8a6d2f"  # teal like the title, gold like the lamp
CROP_TOP, CROP_BOTTOM = 375, 940  # rows kept from the 1920x1230 frames
SETTINGS = ((900, 35), (846, 35), (846, 25))  # (width, quality), best first


def border(width, height):
    """An ASCII frame (+ = |) with a thin gold line inside, on black."""
    base = Image.new("RGB", (width, height), "#000000")
    draw = ImageDraw.Draw(base)
    font = ImageFont.load_default(size=15)

    def put(x, y, char):
        draw.text((x, y), char, font=font, fill=FRAME_COLOUR, anchor="mm")

    left, right, top, bottom = BORDER // 2, width - BORDER // 2, BORDER // 2, height - BORDER // 2
    across = round((right - left) / 11)
    down = round((bottom - top) / 14)
    for i in range(1, across):
        x = left + i * (right - left) / across
        put(x, top, "=")
        put(x, bottom, "=")
    for i in range(1, down):
        y = top + i * (bottom - top) / down
        put(left, y, "|")
        put(right, y, "|")
    for x in (left, right):
        for y in (top, bottom):
            put(x, y, "+")
    draw.rectangle((BORDER - 3, BORDER - 3, width - BORDER + 2, height - BORDER + 2), outline=LINE_COLOUR)
    return base


def load(files, width):
    frames, base = [], None
    inner = width - 2 * BORDER
    for path in files:
        im = Image.open(path).convert("RGB")
        im = im.crop((0, CROP_TOP, im.width, CROP_BOTTOM))
        im = im.resize((inner, round(im.height * inner / im.width)), Image.LANCZOS)
        im = ImageEnhance.Brightness(im).enhance(BRIGHTNESS)
        im = im.point(lambda v: round(255 * (v / 255) ** GAMMA))
        if base is None:
            base = border(width, im.height + 2 * BORDER)
        framed = base.copy()
        framed.paste(im, (BORDER, BORDER))
        frames.append(framed)
    return frames


def main():
    files = sorted(Path(sys.argv[1]).glob("*.png"))
    if not files:
        raise SystemExit("No PNG frames found.")
    for width, quality in SETTINGS:
        frames = load(files, width)
        frames[0].save(OUT, save_all=True, append_images=frames[1:],
                       duration=round(1000 / FPS), loop=0, quality=quality, method=4)
        size = OUT.stat().st_size / 1e6
        print(f"width {width}, quality {quality}: {size:.2f} MB")
        if size <= MAX_MB:
            break


if __name__ == "__main__":
    main()
