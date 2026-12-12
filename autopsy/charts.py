"""Chart images a writer can drop into a newsletter — the track's "embeds" part, as files.

Four charts, 1600x900, dark, with the attribution line inside the image (so a screenshot of a chart
still credits the data). They are also what the page shows, inlined.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
BG = (7, 9, 12)
PANEL = (13, 17, 23)
GRID = (20, 27, 37)
TEXT = (230, 237, 243)
DIM = (139, 152, 169)
FAINT = (91, 103, 121)
ACC = (88, 166, 255)
ACC2 = (163, 113, 247)
GOOD = (63, 185, 80)
BAD = (248, 81, 73)
WARN = (210, 153, 34)

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"

ROOT = Path(__file__).resolve().parent.parent


def f(path, size):
    return ImageFont.truetype(path, size)


def canvas(title, subtitle=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=(11, 14, 19))
    d.text((90, 58), title, font=f(FONT_B, 40), fill=TEXT)
    if subtitle:
        d.text((90, 112), subtitle, font=f(FONT, 24), fill=DIM)
    return img, d


def footer(d, note):
    d.text((90, H - 74), note, font=f(MONO, 18), fill=FAINT)
    d.text((W - 90, H - 40), "Data provided by CoinGecko · On-chain data by GeckoTerminal",
           font=f(MONO, 18), fill=FAINT, anchor="ra")


def pct(v, d=0):
    return "—" if v is None else f"{v * 100:.{d}f}%"


def hours(h):
    if h is None:
        return "—"
    return f"{h:.0f}h" if h < 48 else f"{h / 24:.1f}d"


def survival(data) -> Image.Image:
    s = data["study"]
    km = s["km"]
    img, d = canvas("How long a Solana launch lasts",
                    f"{s['pools']} pools born in one 24-hour window, tracked to age 30 days · Kaplan–Meier")
    plot = [110, 200, W - 140, H - 150]
    d.rectangle(plot, fill=PANEL, outline=GRID)
    xs = [p["hours"] for p in km]
    ys = [p["survival"] for p in km]
    import math
    xmax = max(xs) or 1
    xmin = min(xs) or 1
    for frac in (0.25, 0.5, 0.75):
        y = plot[3] - (plot[3] - plot[1]) * frac
        d.line([(plot[0], y), (plot[2], y)], fill=GRID)
        d.text((plot[0] + 12, y - 24), pct(frac), font=f(MONO, 18), fill=FAINT)
    def scale_x(x):
        return plot[0] + (plot[2] - plot[0]) * (math.log(max(x, xmin)) / math.log(xmax))

    pts = []
    for x, y in zip(xs, ys):
        px = scale_x(x)
        py = plot[3] - (plot[3] - plot[1]) * y
        pts.append((px, py))
    # step curve
    poly = []
    for i, (px, py) in enumerate(pts):
        if i:
            poly.append((px, poly[-1][1]))
        poly.append((px, py))
    d.line(poly, fill=ACC, width=5)
    labels = {1: "1h", 6: "6h", 24: "1d", 72: "3d", 168: "7d", 336: "14d", 720: "30d"}
    for (px, py), x, y in zip(pts, xs, ys):
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=ACC)
        d.text((px, plot[3] + 14), labels.get(int(x), hours(x)), font=f(MONO, 19), fill=FAINT, anchor="ma")
        d.text((px, py - 36), pct(y), font=f(MONO, 20), fill=TEXT, anchor="ma")
    footer(d, "still trading = ≥$1,000 of trailing 24h volume · log age axis · censored pools stay in the risk set")
    return img


def concentration(data) -> Image.Image:
    s = data["study"]["concentration"]
    img, d = canvas("Where a launch's volume actually prints",
                    "share of lifetime traded volume, by how old the pool was · solid = the median pool, outline = all dollars")
    rows = [
        ("first hour", s["median_share_first_hour"], s["weighted_share_first_hour"], ACC),
        ("first day", s["median_share_first_day"], s["weighted_share_first_day"], ACC2),
        ("first week", s["median_share_first_week"], None, WARN),
    ]
    left, right = 330, W - 170
    top = 250
    for i, (label, median, weighted, color) in enumerate(rows):
        y = top + i * 175
        d.text((110, y), label, font=f(FONT_B, 30), fill=TEXT)
        span = right - left
        bar_h = 34
        d.rounded_rectangle([left, y, left + max(span * (median or 0), 4), y + bar_h], 8, fill=color)
        d.text((left + span * (median or 0) + 16, y + 2), pct(median, 1), font=f(MONO, 27), fill=color)
        if weighted is not None:
            w_top = y + bar_h + 12
            d.rounded_rectangle([left, w_top, left + max(span * weighted, 4), w_top + bar_h], 8, outline=color, width=3)
            d.text((left + span * weighted + 16, w_top + 2), pct(weighted, 1) + " of all dollars",
                   font=f(MONO, 24), fill=DIM)
        d.text((110, y + bar_h + 18), "median pool", font=f(FONT, 20), fill=FAINT)
    footer(d, "every window is anchored at the pool's birth · a pool that opened into silence earns a zero")
    return img


def liquidity(data) -> Image.Image:
    s = data["study"]["liquidity"]
    img, d = canvas("What is left, thirty days later",
                    f"{s['pools']} real pools · {s['reserve_total_usd']:,.0f} USD of liquidity between them")
    steps = [
        ("holds any liquidity", s["pools"], ACC),
        ("holds ≥ $1,000", s["with_1000_usd"], ACC),
        ("holds ≥ $10,000", s["with_10000_usd"], ACC2),
        ("holds ≥ $100,000", s["with_100000_usd"], WARN),
    ]
    top = 250
    for i, (label, n, color) in enumerate(steps):
        y = top + i * 140
        d.text((110, y), label, font=f(FONT, 28), fill=TEXT)
        bar_w = (W - 800) * (n / max(s["pools"], 1))
        d.rounded_rectangle([420, y - 4, 420 + max(bar_w, 3), y + 46], 9, fill=tuple(color))
        d.text((430 + bar_w, y + 4), f"{n}", font=f(MONO, 30), fill=tuple(color))
        d.text((560 + bar_w, y + 10), pct(n / max(s["pools"], 1), 1), font=f(MONO, 22), fill=FAINT)
    footer(d, "measured at capture from each pool's own reserve")
    return img


def venues(data) -> Image.Image:
    rows = [r for r in data["study"]["by_venue"] if r["n"] >= 3][:8]
    img, d = canvas("Silence by venue", "share of each venue's cohort pools that had stopped trading")
    top = 230
    for i, row in enumerate(rows):
        y = top + i * 74
        d.text((110, y), row["label"], font=f(MONO, 24), fill=TEXT)
        bar_w = (W - 900) * row["dead_share"]
        color = BAD if row["dead_share"] > 0.6 else (WARN if row["dead_share"] > 0.3 else GOOD)
        d.rounded_rectangle([430, y + 2, 430 + max(bar_w, 3), y + 38], 8, fill=color)
        d.text((440 + bar_w, y + 4), pct(row["dead_share"]), font=f(MONO, 24), fill=color)
        # fixed annotation column: at a bar-relative x the last columns ran off the 1600px canvas
        d.text((1250, y + 6), f"n={row['n']} · life {hours(row['median_lifetime_hours'])}",
               font=f(FONT, 20), fill=FAINT)
    footer(d, "venues with at least 3 pools in the cohort")
    return img


def write_all(data, out_dir=None) -> Path:
    target = Path(out_dir) if out_dir else ROOT / "charts"
    target.mkdir(parents=True, exist_ok=True)
    images = {"1-survival.png": survival(data), "2-volume.png": concentration(data),
              "3-liquidity.png": liquidity(data), "4-venues.png": venues(data)}
    for name, img in images.items():
        img.save(target / name)
    return target


def as_base64(data) -> dict:
    import base64
    import io

    out = {}
    for name, img in {"1-survival.png": survival(data), "2-volume.png": concentration(data),
                      "3-liquidity.png": liquidity(data), "4-venues.png": venues(data)}.items():
        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
        out[name] = base64.b64encode(buffer.getvalue()).decode()
    return out
