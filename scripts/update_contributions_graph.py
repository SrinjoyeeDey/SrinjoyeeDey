"""Fetch SrinjoyeeDey's live GitHub contributions and render theme-aware SVGs + animated yellow buddy roaming GIFs."""

import json
import math
import os
import urllib.request
from PIL import Image, ImageDraw, ImageFont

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


def sample_smooth_curve(pts, min_y, max_y, samples_per_seg=16):
    out = []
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
        for k in range(samples_per_seg):
            t = k / float(samples_per_seg)
            mt = 1.0 - t
            x = mt**3 * p1[0] + 3 * mt**2 * t * c1x + 3 * mt * t**2 * c2x + t**3 * p2[0]
            y = mt**3 * p1[1] + 3 * mt**2 * t * c1y + 3 * mt * t**2 * c2y + t**3 * p2[1]
            out.append((x, y))
    out.append(pts[-1])
    return out


def render_svg(recent, total_year, dark=True):
    W, H = 820, 290
    ml, mr, mt, mb = 64, 34, 54, 48
    cw = W - ml - mr
    ch = H - mt - mb

    if dark:
        bg, border, grid = "#141414", "#454545", "#333333"
        title_col, axis_col = "#F5F5F0", "#888888"
        line_col, area_col, area_op = "#F2D34F", "#F2D34F", "0.18"
        dot_col, dot_ring = "#F5F5F0", "#F2D34F"
    else:
        bg, border, grid = "#FFFFFF", "#D0D7DE", "#D8DEE4"
        title_col, axis_col = "#181818", "#57606A"
        line_col, area_col, area_op = "#D4A017", "#F2D34F", "0.24"
        dot_col, dot_ring = "#FFFFFF", "#B8860B"

    counts = [item["count"] for item in recent]
    step = max(1, math.ceil((max(counts) if counts else 5) / 4.0))
    y_max = max(4, step * 4)

    n = len(recent)
    pts = [(ml + (cw * i / max(1, n - 1)), mt + ch - (ch * (item["count"] / y_max))) for i, item in enumerate(recent)]

    line_d = catmull_rom_to_bezier(pts, mt, mt + ch)
    area_d = f"{line_d} L {pts[-1][0]:.2f} {mt + ch:.2f} L {pts[0][0]:.2f} {mt + ch:.2f} Z"

    grid_lines, y_labels, x_labels, dots = [], [], [], []
    for k in range(5):
        val = int(round(y_max * k / 4))
        gy = mt + ch - (ch * k / 4)
        grid_lines.append(f'<line x1="{ml}" y1="{gy:.1f}" x2="{ml + cw}" y2="{gy:.1f}" stroke="{grid}" stroke-width="1" stroke-dasharray="4 4"/>')
        y_labels.append(f'<text x="{ml - 10}" y="{gy + 4:.1f}" text-anchor="end" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}">{val}</text>')
    for i, item in enumerate(recent):
        px = pts[i][0]
        day_num = item["date"].split("-")[-1].lstrip("0") or "0"
        if i % 2 == 0 or i == n - 1:
            grid_lines.append(f'<line x1="{px:.1f}" y1="{mt}" x2="{px:.1f}" y2="{mt + ch}" stroke="{grid}" stroke-width="1" stroke-dasharray="4 4"/>')
        x_labels.append(f'<text x="{px:.1f}" y="{mt + ch + 18}" text-anchor="middle" font-size="11" font-family="Verdana, DejaVu Sans, sans-serif" fill="{axis_col}">{day_num}</text>')
    for px, py in pts:
        dots.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.6" fill="{dot_col}" stroke="{dot_ring}" stroke-width="1.6"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="My Contributions graph for {USERNAME}">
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


def load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_dashed_line(d, x0, y0, x1, y1, color, dash=5, gap=4):
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist == 0:
        return
    ux, uy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        d.line([(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)], fill=color, width=1)
        pos += dash + gap


def draw_yellow_buddy(step=0, blink=False, steam_phase=0, laptop_pulse=0, facing_right=True, bob=0):
    """Pure-Pillow cute yellow pixel coding buddy with steaming coffee mug & black laptop (36x26 -> 2x = 72x52)."""
    W, H = 36, 26
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()

    def rect(x0, y0, x1, y1, col):
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                px[x, y] = col

    Y_MAIN  = (242, 211, 79, 255)
    Y_LIGHT = (252, 232, 136, 255)
    Y_SIDE  = (212, 170, 38, 255)
    Y_DARK  = (176, 134, 22, 255)
    EYE_BLK = (18, 18, 18, 255)
    BLUSH   = (244, 168, 92, 255)
    MUG_W   = (248, 244, 234, 255)
    MUG_S   = (222, 206, 180, 255)
    COFFEE  = (56, 36, 24, 255)
    ST1     = (245, 220, 138, 255)
    ST2     = (232, 198, 96, 255)
    LAP_B   = (34, 34, 36, 255)
    LAP_T   = (64, 64, 68, 255)
    LAP_D   = (16, 16, 18, 255)
    LAP_DOT = (248, 248, 244, 255)

    by = bob
    # Legs
    rl_y = 1 if step == 1 else 0
    rr_y = 0 if step == 1 else 1
    rect(11, 19 + rl_y, 12, 22 + rl_y, Y_DARK)
    rect(18, 19 + rr_y, 19, 22 + rr_y, Y_SIDE)
    rect(14, 19 + rr_y, 15, 23 + rr_y, Y_MAIN)
    rect(13, 20 + rr_y, 13, 22 + rr_y, Y_SIDE)
    rect(21, 19 + rl_y, 22, 23 + rl_y, Y_MAIN)
    # 3D side bevel
    rect(8, 7 + by, 9, 18 + by, Y_DARK)
    rect(7, 9 + by, 7, 17 + by, Y_DARK)
    rect(10, 6 + by, 10, 19 + by, Y_SIDE)
    # Main body
    rect(11, 5 + by, 24, 19 + by, Y_MAIN)
    rect(10, 6 + by, 10, 18 + by, Y_MAIN)
    rect(25, 6 + by, 25, 18 + by, Y_MAIN)
    rect(11, 5 + by, 23, 5 + by, Y_LIGHT)
    rect(11, 19 + by, 24, 19 + by, Y_SIDE)
    # Arms
    rect(7, 13 + by, 10, 14 + by, Y_SIDE)
    rect(8, 13 + by, 10, 13 + by, Y_MAIN)
    rect(25, 13 + by, 27, 14 + by, Y_MAIN)
    rect(26, 12 + by, 27, 12 + by, Y_MAIN)
    # Eyes
    if blink:
        rect(14, 10 + by, 16, 10 + by, EYE_BLK)
        rect(21, 10 + by, 23, 10 + by, EYE_BLK)
    else:
        px[14, 10 + by] = EYE_BLK
        px[15, 9 + by]  = EYE_BLK
        px[16, 10 + by] = EYE_BLK
        px[21, 10 + by] = EYE_BLK
        px[22, 9 + by]  = EYE_BLK
        px[23, 10 + by] = EYE_BLK
    px[13, 12 + by] = BLUSH
    px[24, 12 + by] = BLUSH
    # Coffee mug + steam
    px[7, 13 + by] = MUG_S
    px[7, 14 + by] = MUG_S
    rect(1, 12 + by, 6, 17 + by, MUG_W)
    rect(1, 12 + by, 2, 17 + by, MUG_S)
    rect(2, 17 + by, 5, 17 + by, MUG_S)
    rect(2, 12 + by, 5, 13 + by, COFFEE)
    rect(3, 11 + by, 4, 11 + by, MUG_W)
    st = steam_phase % 3
    if st == 0:
        px[3, 9 + by] = ST1; px[4, 7 + by] = ST2; px[3, 5 + by] = ST2
    elif st == 1:
        px[2, 8 + by] = ST1; px[4, 6 + by] = ST1; px[5, 4 + by] = ST2
    else:
        px[4, 9 + by] = ST1; px[3, 7 + by] = ST2; px[2, 5 + by] = ST2
    # Laptop
    rect(19, 22, 24, 23, LAP_D)
    rect(19, 21, 22, 22, LAP_B)
    rect(22, 16, 33, 22, LAP_B)
    rect(22, 16, 33, 16, LAP_T)
    rect(22, 23, 32, 23, LAP_D)
    rect(33, 16, 34, 21, LAP_B)
    dc = Y_MAIN if laptop_pulse % 4 == 3 else LAP_DOT
    px[26, 18] = dc; px[28, 19] = LAP_DOT; px[27, 20] = dc

    if not facing_right:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


def render_roamer_gif(recent, total_year, out_path, dark=True):
    # Exact integer 2x pixel scale (36*2=72, 26*2=52) keeps every pixel razor sharp!
    OW, OH = 900, 386
    sp_w, sp_h = 72, 52
    # Inner graph card sits centered inside
    gx0, gy0 = 54, 56
    gx1, gy1 = OW - 54, OH - 56
    gw, gh = gx1 - gx0, gy1 - gy0

    if dark:
        outer_bg  = (13, 17, 23, 255)      # GitHub Dark seamless match
        card_bg   = (20, 20, 20, 255)      # #141414
        border    = (69, 69, 69, 255)      # #454545
        grid      = (51, 51, 51, 255)      # #333333
        title_col = (245, 245, 240, 255)
        axis_col  = (136, 136, 136, 255)
        line_col  = (242, 211, 79, 255)    # #F2D34F
        area_rgba = (242, 211, 79, 44)
        dot_fill  = (245, 245, 240, 255)
        dot_ring  = (242, 211, 79, 255)
    else:
        outer_bg  = (255, 255, 255, 255)   # GitHub Light seamless match
        card_bg   = (255, 255, 255, 255)
        border    = (208, 215, 222, 255)
        grid      = (216, 222, 228, 255)
        title_col = (24, 24, 24, 255)
        axis_col  = (87, 96, 106, 255)
        line_col  = (212, 160, 23, 255)
        area_rgba = (242, 211, 79, 64)
        dot_fill  = (255, 255, 255, 255)
        dot_ring  = (184, 134, 11, 255)

    f_title = load_font(15, bold=True)
    f_mono  = load_font(11, bold=False)
    f_axis  = load_font(11, bold=False)

    # Render static base graph once
    base = Image.new("RGBA", (OW, OH), outer_bg)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=6, fill=card_bg, outline=border, width=2)

    # Chart coordinates inside card
    ml, mr, mt, mb = gx0 + 56, gx1 - 30, gy0 + 48, gy1 - 44
    cw, ch = mr - ml, mb - mt

    tw = d.textbbox((0, 0), "My Contributions", font=f_title)[2]
    d.text((gx0 + (gw - tw) // 2, gy0 + 16), "My Contributions", font=f_title, fill=title_col)
    yr_lbl = f"{total_year} in last year"
    yw = d.textbbox((0, 0), yr_lbl, font=f_mono)[2]
    d.text((mr - yw, gy0 + 19), yr_lbl, font=f_mono, fill=axis_col)

    counts = [item["count"] for item in recent]
    step = max(1, math.ceil((max(counts) if counts else 5) / 4.0))
    y_max = max(4, step * 4)

    n = len(recent)
    pts = [(ml + (cw * i / max(1, n - 1)), mb - (ch * (item["count"] / y_max))) for i, item in enumerate(recent)]

    # Dashed grid
    for k in range(5):
        val = str(int(round(y_max * k / 4)))
        gy = mb - (ch * k / 4)
        draw_dashed_line(d, ml, gy, mr, gy, grid)
        vw = d.textbbox((0, 0), val, font=f_axis)[2]
        d.text((ml - 10 - vw, gy - 6), val, font=f_axis, fill=axis_col)
    for i, item in enumerate(recent):
        px_i = pts[i][0]
        day_num = item["date"].split("-")[-1].lstrip("0") or "0"
        if i % 2 == 0 or i == n - 1:
            draw_dashed_line(d, px_i, mt, px_i, mb, grid)
        dw = d.textbbox((0, 0), day_num, font=f_axis)[2]
        d.text((px_i - dw // 2, mb + 8), day_num, font=f_axis, fill=axis_col)

    # Bottom axis title "Days"
    dw_lbl = d.textbbox((0, 0), "Days", font=f_axis)[2]
    d.text((ml + (cw - dw_lbl) // 2, gy1 - 20), "Days", font=f_axis, fill=axis_col)

    # Smooth area & line
    curve = sample_smooth_curve(pts, mt, mb, samples_per_seg=12)
    overlay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    poly = curve + [(pts[-1][0], mb), (pts[0][0], mb)]
    od.polygon(poly, fill=area_rgba)
    base.alpha_composite(overlay)
    d = ImageDraw.Draw(base)
    d.line(curve, fill=line_col, width=3, joint="curve")
    for px_i, py_i in pts:
        d.ellipse([px_i - 4, py_i - 4, px_i + 4, py_i + 4], fill=dot_fill, outline=dot_ring, width=2)

    # Build continuous CLOCKWISE perimeter path right around the 4 outer edges of the chart card!
    # Buddy perches right ON all 4 outer edges of the chart card!
    top_y = gy0 - sp_h + 2
    bot_y = gy1 - 2
    right_x = gx1 - 12
    left_x = gx0 - sp_w + 12

    waypoints = []
    # Top border: Left -> Right (extra cute blink in center!)
    for k in range(17):
        x = int(round(left_x + (right_x - left_x) * (k / 16.0)))
        waypoints.append((x, top_y, True, k == 8, 120))
    # Right border: Top -> Bottom
    for k in range(1, 9):
        y = int(round(top_y + (bot_y - top_y) * (k / 8.0)))
        waypoints.append((right_x, y, True, False, 130))
    # Bottom border: Right -> Left (flipped facing left!)
    for k in range(1, 17):
        x = int(round(right_x - (right_x - left_x) * (k / 16.0)))
        waypoints.append((x, bot_y, False, k == 8, 120))
    # Left border: Bottom -> Top
    for k in range(1, 8):
        y = int(round(bot_y - (bot_y - top_y) * (k / 8.0)))
        waypoints.append((left_x, y, False, False, 130))

    # Render frames with buddy perched/roaming right on the card borders!
    frames_rgb = []
    durs = []
    for idx, (bx, by, facing_r, do_blink, dur) in enumerate(waypoints):
        fr = base.copy()
        buddy = draw_yellow_buddy(
            step=idx % 2,
            blink=do_blink,
            steam_phase=idx,
            laptop_pulse=idx,
            facing_right=facing_r,
            bob=(-1 if idx % 2 == 0 else 0),
        ).resize((sp_w, sp_h), Image.NEAREST)
        # Subtle cute hop perpendicular to travel? Just small 1px bob looks crisp on all 4 sides!
        fr.alpha_composite(buddy, (max(0, min(OW - sp_w, bx)), max(0, min(OH - sp_h, by))))
        frames_rgb.append(fr.convert("RGB"))
        durs.append(dur)

    # Single shared global palette so colors stay razor sharp & delta GIF stays lightweight!
    sample = frames_rgb[8].copy()
    pal_im = sample.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    gframes = [fr.quantize(palette=pal_im, dither=Image.Dither.NONE) for fr in frames_rgb]
    gframes[0].save(
        out_path,
        format="GIF",
        save_all=True,
        append_images=gframes[1:],
        duration=durs,
        loop=0,
        optimize=True,
    )
    print(f"Wrote {out_path}: {len(gframes)} frames, {OW}x{OH}, {os.path.getsize(out_path)/1024:.1f} KB")


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    recent, total_year = fetch_recent_contributions(days=15)
    for is_dark, sname, gname in [
        (True, "contributions-dark.svg", "contributions-roamer-dark.gif"),
        (False, "contributions-light.svg", "contributions-roamer-light.gif"),
    ]:
        with open(os.path.join(ASSETS_DIR, sname), "w", encoding="utf-8") as f:
            f.write(render_svg(recent, total_year, dark=is_dark))
        render_roamer_gif(recent, total_year, os.path.join(ASSETS_DIR, gname), dark=is_dark)


if __name__ == "__main__":
    main()
