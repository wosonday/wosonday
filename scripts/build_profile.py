"""Build the GitHub stats card used by the profile README.

Writes assets/github-light.svg and assets/github-dark.svg with contributions in
the last 12 months, stars, public repositories, followers, optional profile views
(from PROFILE_VIEWS_URL or PROFILE_VIEWS), and a language bar.
Only the standard library is used. Needs a token in GITHUB_TOKEN or GH_TOKEN
(the default GitHub Actions token is enough).
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USER = os.environ.get("PROFILE_USER", "wosonday")

W, H = 860, 128
SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"

# GitHub Primer colours, so the card blends into the profile page in both themes.
THEMES = {
    "light": {"text": "#1f2328", "muted": "#59636e", "line": "#d1d9e0"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "line": "#3d444d"},
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def read_cached_views() -> int | None:
    """Read the last rendered profile view count from github-light.svg if present."""
    svg_path = ASSETS / "github-light.svg"
    if not svg_path.exists():
        return None
    content = svg_path.read_text(encoding="utf-8")
    match = re.search(r"([\d,]+)\s+profile views", content)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def fetch_views(url: str) -> int | None:
    """Fetch total profile views from the Worker /stats endpoint, falling back to cache."""
    normalized = url.strip().rstrip("/")
    if not normalized.endswith("/stats"):
        normalized = f"{normalized}/stats"
    req = urllib.request.Request(
        normalized,
        headers={"User-Agent": "profile-card", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            payload = json.load(r)
        views = payload.get("views")
        if not isinstance(views, int) or isinstance(views, bool) or views < 0:
            raise ValueError(f"Invalid views payload: {payload!r}")
        return views
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        print(f"Warning: failed to fetch profile views from {normalized}: {exc}", file=sys.stderr)
        return read_cached_views()


def resolve_views() -> int | None:
    """Resolve profile views from PROFILE_VIEWS_URL or PROFILE_VIEWS env vars."""
    url = os.environ.get("PROFILE_VIEWS_URL", "").strip()
    if url:
        return fetch_views(url)
    raw_views = os.environ.get("PROFILE_VIEWS", "").strip()
    if raw_views:
        try:
            views = int(raw_views)
        except ValueError as exc:
            raise SystemExit(f"Invalid PROFILE_VIEWS value: {raw_views!r}") from exc
        if views < 0:
            raise SystemExit(f"Invalid PROFILE_VIEWS value: {raw_views!r}")
        return views
    return None


def fetch(login: str, token: str, views: int | None = None) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    u = payload["data"]["user"]

    sizes, colours = Counter(), {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
            colours[e["node"]["name"]] = e["node"]["color"] or "#8b949e"
    total = sum(sizes.values()) or 1
    langs = [(n, 100 * s / total, colours[n]) for n, s in sizes.most_common(5)]
    other = 100 - sum(p for _, p, _ in langs)
    if other >= 0.1:
        langs.append(("Other", other, "#8b949e"))

    stats = [
        (
            u["contributionsCollection"]["contributionCalendar"][
                "totalContributions"
            ],
            "contributions in 12 months",
        ),
        (sum(r["stargazerCount"] for r in u["repositories"]["nodes"]), "stars"),
        (u["repositories"]["totalCount"], "public repositories"),
        (u["followers"]["totalCount"], "followers"),
    ]
    if views is not None:
        stats.append((views, "profile views"))

    return {
        "stats": stats,
        "languages": langs,
    }


def text(x, y, s, *, size, fill, family=SANS, weight=400):
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}">{escape(str(s))}</text>'
    )


def card(theme: dict, data: dict) -> str:
    stats = data["stats"]
    if len(stats) == 5:
        height = 148
        # 2-row left grid: (contributions, profile views) on top; (stars, repos, followers) below.
        positions = (
            (26, 48, 66),
            (26, 104, 122),
            (116, 104, 122),
            (276, 104, 122),
            (276, 48, 66),
        )
        val_size = 26
        lx, title_y, bar_w, bar_y = 474, 44, 360, 56
        legend_x_step, legend_y0, legend_y_step = 122, 92, 26
    else:
        height = H
        positions = (
            (26, 64, 88),
            (216, 64, 88),
            (284, 64, 88),
            (420, 64, 88),
        )
        val_size = 28
        lx, title_y, bar_w, bar_y = 520, 34, 314, 46
        legend_x_step, legend_y0, legend_y_step = 108, 80, 24

    body = [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{height - 1}" rx="6" fill="none" stroke="{theme["line"]}"/>'
    ]
    for (x, vy, ly), (value, label) in zip(positions, stats):
        body.append(
            text(x, vy, f"{value:,}", size=val_size, fill=theme["text"], family=SERIF)
        )
        body.append(text(x, ly, label, size=13, fill=theme["muted"]))

    body.append(text(lx, title_y, "Languages", size=14, fill=theme["text"], weight=600))
    body.append(
        f'<clipPath id="bar"><rect x="{lx}" y="{bar_y}" width="{bar_w}" height="8" rx="4"/></clipPath><g clip-path="url(#bar)">'
    )
    bx = lx
    for _, pct, colour in data["languages"]:
        w = bar_w * pct / 100
        body.append(
            f'<rect x="{bx:.1f}" y="{bar_y}" width="{w + 0.5:.1f}" height="8" fill="{colour}"/>'
        )
        bx += w
    body.append("</g>")
    for i, (name, pct, colour) in enumerate(data["languages"]):
        cx = lx + (i % 3) * legend_x_step
        cy = legend_y0 + (i // 3) * legend_y_step
        body.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{colour}"/>')
        body.append(
            f'<text x="{cx + 16}" y="{cy}" font-family="{SANS}" font-size="13" fill="{theme["text"]}">'
            f'{escape(name)} <tspan fill="{theme["muted"]}">{pct:.1f}%</tspan></text>'
        )

    label = escape(
        "GitHub: "
        + ", ".join(f"{v:,} {l}" for v, l in stats)
        + ". Languages: "
        + ", ".join(f"{n} {p:.1f}%" for n, p, _ in data["languages"])
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
        f'role="img" aria-label="{label}"><title>{label}</title>{"".join(body)}</svg>\n'
    )


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN or GH_TOKEN.")
    views = resolve_views()
    data = fetch(USER, token, views=views)
    ASSETS.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        (ASSETS / f"github-{mode}.svg").write_text(card(theme, data), encoding="utf-8")
    print("wrote github-light.svg and github-dark.svg:", data["stats"])


if __name__ == "__main__":
    main()
