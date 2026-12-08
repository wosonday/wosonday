"""Ve hai dang bang ky tu: moi o co mot do sang, do sang doi thanh ky tu."""

import math
import os
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

RAMP = " .:-=+*#%@"  # toi -> sang
WIDTH, HEIGHT = 60, 18
CX, LAMP_Y, SEA_Y = 30, 4, 15
SVG_PATH = Path(__file__).resolve().parent.parent / "assets" / "lighthouse.svg"


def shade(b):
    """Tra ve mot ky tu trong RAMP ung voi do sang b (binh thuong tu 0 den 1)."""
    b = max(0.0, min(1.0, b))
    index = int(b * (len(RAMP) - 1))
    return RAMP[index]


def beam(dx, t):
    """Do sang cua tia tai khoang cach ngang dx."""
    base = 0.8 - abs(dx) / 35
    if dx * math.cos(t) < 0:
        return 0.0
    return base * abs(math.cos(t))


def brightness(x, y, t):
    """Do sang cua o (x, y). x tang sang phai, y tang xuong duoi."""
    dx, dy = x - CX, y - LAMP_Y
    if abs(dx) <= 2 and -1 <= dy <= 0:  # buong den
        return 1.3
    if 0 < dy and y < SEA_Y and abs(dx) <= 2 + dy // 4:  # than thap, soc ngang
        return 0.8 if (dy // 3) % 2 == 0 else 0.4
    if y >= SEA_Y:  # song bien
        return 0.25 + 0.2 * math.sin(x * 0.6 + y * 1.7)
    if abs(dy) <= abs(dx) * 0.15:  # tia sang, mo dan theo khoang cach
        return beam(dx, t)
    return 0.0  # troi dem


def render(t):
    return "\n".join(
        "".join(shade(brightness(x, y, t)) for x in range(WIDTH)) for y in range(HEIGHT)
    )


def animate(fps=12, period=4.0):
    """Ve lai ca luoi lien tuc; period la so giay den quay het mot vong."""
    os.system("")  # bat ma ANSI tren console Windows
    print("\033[2J", end="")  # xoa man hinh mot lan
    start = time.monotonic()
    try:
        while True:
            t = (time.monotonic() - start) * 2 * math.pi / period
            print("\033[H" + render(t), flush=True)  # ve de tu goc tren trai
            time.sleep(1 / fps)
    except KeyboardInterrupt:
        pass


def to_svg(frames=24, period=4.0):
    """Tao san cac khung roi cho SVG hien lan luot, nhu so lat."""
    cw, lh, pad = 10, 18, 12  # rong o chu, cao dong, le
    w, h = WIDTH * cw + 2 * pad, HEIGHT * lh + 2 * pad
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'role="img" aria-label="ASCII lighthouse with a rotating beam">',
        f'<rect width="{w}" height="{h}" rx="8" fill="#0d1117"/>',
        '<g font-family="Consolas, Menlo, DejaVu Sans Mono, monospace" font-size="16" fill="#e6edf3">',
    ]
    for i in range(frames):
        t = i * 2 * math.pi / frames
        shown = "visible" if i == 0 else "hidden"  # khung 0 la anh tinh du phong
        out.append(f'<g visibility="{shown}">')
        out.append(
            f'<animate attributeName="visibility" values="visible;hidden" keyTimes="0;{1 / frames:.6f}" '
            f'calcMode="discrete" dur="{period}s" begin="{i * period / frames:.6f}s" repeatCount="indefinite"/>'
        )
        for row, line in enumerate(render(t).split("\n")):
            if line.strip():
                out.append(
                    f'<text x="{pad}" y="{pad + 14 + row * lh}" xml:space="preserve" '
                    f'textLength="{WIDTH * cw}">{escape(line)}</text>'
                )
        out.append("</g>")
    out.append("</g></svg>\n")
    return "\n".join(out)


def check():
    cases = {-0.2: " ", 0.0: " ", 0.5: "=", 1.0: "@", 1.3: "@"}
    for b, want in cases.items():
        got = shade(b)
        assert got == want, f"shade({b}) = {got!r}, can {want!r}"


if __name__ == "__main__":
    check()
    if "--svg" in sys.argv:
        SVG_PATH.write_text(to_svg(), encoding="utf-8")
        print("da ghi", SVG_PATH)
    else:
        animate()
