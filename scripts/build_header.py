"""Join frames from capture_frames.js into the animated header of the README.

Usage: python scripts/build_header.py <frame dir>
Needs Pillow with WebP support.
"""

import sys
from pathlib import Path

from PIL import Image, ImageEnhance

OUT = Path(__file__).resolve().parent.parent / "assets" / "lighthouse-storm.webp"
FPS = 12
BRIGHTNESS = 1.25  # 1.0 keeps the colours of lighthouse.html
MAX_MB = 8.5
CROP_TOP, CROP_BOTTOM = 240, 940  # rows kept from the 1680x1230 frames
SETTINGS = ((900, 35), (846, 35), (846, 25))  # (width, quality), best first


def load(files, width):
    frames = []
    for path in files:
        im = Image.open(path).convert("RGB")
        im = im.crop((0, CROP_TOP, im.width, CROP_BOTTOM))
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        frames.append(ImageEnhance.Brightness(im).enhance(BRIGHTNESS))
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
