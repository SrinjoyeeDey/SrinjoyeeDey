"""Fetch SrinjoyeeDey's live GitHub contributions and render theme-aware SVG graphs."""

import json
import math
import os
import urllib.request

USERNAME = "SrinjoyeeDey"
API_URL = f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last"

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")


def fetch_recent_contributions(days=15):
    req = urllib.request.Request(API_URL, headers={"User-Agent": "srinjoyee-readme-graph/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    items = data.get("contributions", [])
    recent = items[-days:]
    total_year = data.get("total", {}).get("lastYear", 0)
    return recent, total_year


def catmull_rom_to_bezier(pts, min_y, max_y):
    """Build a smooth SVG cubic Bezier path through points, clamped safely within chart bounds."""
    if len(pts) < 2:
        return ""
    d = [f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"]
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[i + 2] if i + 2 < n else pts[i + 1]

        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = max(min_y, min(max_y, p1[1] + (p2[1] - p0[1]) / 6.0))
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = max(min_y, min(max_y, p2[1] - (p3[1] - p1[1]) / 6.0))
        d.append(f"C {c1x:.2f} {c1y:.2f}, {c2x:.2f} {c2y:.2f}, {p2[0]:.2f} {p2[1]:.2f}")
    return " ".join(d)


def render_svg(recent, total_year, dark=True):
    W, H = 820, 290
    ml, mr, mt, mb = 64, 34, 54, 48
    cw = W - ml - mr
    ch = H - mt - mb

    if dark:
        bg = "#141414"
        border = "#454545"
        grid = "#333333"
        title_col = "#F5F5F0"
        axis_col = "#888888"
        line_col = "#F2D34F"
        area_col = "#F2D34F"
        area_op = "0.18"
        dot_col = "#F5F5F0"
        dot_ring = "#F2D34F"
    else:
        bg = "#FFFFFF"
        border = "#D0D7DE"
        grid = "#D8DEE4"
        title_col = "#181818"
        axis_col = "#57606A"
        line_col = "#D4A017"
        area_col = "#F2D34F"
        area_op = "0.24"
        dot_col = "#FFFFFF"
        dot_ring = "#B8860B"

    counts = [item["count"] for item in recent]
    raw_max = max(counts) if counts else 5
    # Nice rounded ceiling divisible by 4 or 5
    step = max(1, math.ceil(raw_max / 4.0))
    if step == 3:
        step = 3
    y_max = max(4, step * 4)

    n = len(recent)
    pts = []
    for i, item in enumerate(recent):
        px = ml + (cw * i / max(1, n - 1))
        py = mt + ch - (ch * (item["count"] / y_max))
        pts.append((px, py))

    line_d = catmull_rom_to_bezier(pts, mt, mt + ch)
    area_d = f"{line_d} L {pts[-1][0]:.2f} {mt + ch:.2f} L {pts[0][0]:.2f} {mt + ch:.2f} Z"

    grid_lines = []
    y_labels = []
    for k in range(5):
        val = int(round(y_max * k / 4))
        gy = mt + ch - (ch * k / 4)
        grid_lines.append(
            f'<line x1="{ml}" y1="{gy:.1f}" x2="{ml + cw}" y2="{gy:.1f}" stroke="{grid}" stroke-width="1" stroke-dasharray="4 4"/>'
        )
        y_labels.append(
            f'<text x="{ml - 10}" y="{gy + 4:.1f}" text-anchor="end" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}">{val}</text>'
        )

    x_labels = []
    for i, item in enumerate(recent):
        px = pts[i][0]
        day_num = item["date"].split("-")[-1].lstrip("0") or "0"
        if i % 2 == 0 or i == n - 1:
            grid_lines.append(
                f'<line x1="{px:.1f}" y1="{mt}" x2="{px:.1f}" y2="{mt + ch}" stroke="{grid}" stroke-width="1" stroke-dasharray="4 4"/>'
            )
        x_labels.append(
            f'<text x="{px:.1f}" y="{mt + ch + 18}" text-anchor="middle" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}">{day_num}</text>'
        )

    dots = []
    for px, py in pts:
        dots.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.6" fill="{dot_col}" stroke="{dot_ring}" stroke-width="1.6"/>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="My Contributions graph for {USERNAME}">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{area_col}" stop-opacity="{area_op}"/>
      <stop offset="100%" stop-color="{area_col}" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="6" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <text x="{W / 2:.1f}" y="30" text-anchor="middle" font-size="15" font-weight="700" font-family="Verdana, DejaVu Sans, sans-serif" fill="{title_col}">My Contributions</text>
  <text x="{W - mr}" y="30" text-anchor="end" font-size="11" font-family="ui-monospace, Menlo, Consolas, monospace" fill="{axis_col}">{total_year} in last year</text>
  {"".join(grid_lines)}
  {"".join(y_labels)}
  {"".join(x_labels)}
  <text x="18" y="{mt + ch / 2:.1f}" text-anchor="middle" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}" transform="rotate(-90 18 {mt + ch / 2:.1f})">Contributions</text>
  <text x="{ml + cw / 2:.1f}" y="{H - 10}" text-anchor="middle" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}">Days</text>
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="{line_col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
  {"".join(dots)}
</svg>
'''
    return svg


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    recent, total_year = fetch_recent_contributions(days=15)
    for is_dark, fname in [(True, "contributions-dark.svg"), (False, "contributions-light.svg")]:
        out = os.path.join(ASSETS_DIR, fname)
        with open(out, "w", encoding="utf-8") as f:
            f.write(render_svg(recent, total_year, dark=is_dark))
        print(f"Wrote {out} ({len(recent)} days, total={total_year})")


if __name__ == "__main__":
    main()
