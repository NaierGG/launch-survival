"""One self-contained page: the charts inlined, the story, the tables, the thread."""

from __future__ import annotations

import json
from pathlib import Path

from . import brief, charts

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "web" / "index.html"
PLACEHOLDER = "/*__DATA__*/null"


def payload(data: dict) -> dict:
    s = data["study"]
    pools = sorted(data["pools"], key=lambda p: -p["volume_total_usd"])
    total = sum(p["volume_total_usd"] for p in pools) or 1.0
    top = []
    for p in pools[:40]:
        top.append({
            "name": p["name"], "dex": p["dex"], "born": p["born_iso"], "bars": p["bars"],
            "dead": p["dead"], "lifetime_hours": p["lifetime_hours"],
            "volume_total_usd": p["volume_total_usd"], "reserve_usd": p["reserve_usd"],
            "share_first_day": p["share_first_day"], "volume_share": p["volume_total_usd"] / total,
        })
    return {
        "captured_at_iso": data["captured_at_iso"],
        "cohort_size": data["cohort_size"],
        "study": s,
        "top_pools": top,
        "findings": brief.headline(data),
        "thread": brief.thread(data),
        "charts": charts.as_base64(data),
    }


def render(data: dict) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    blob = json.dumps(payload(data), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return template.replace(PLACEHOLDER, blob)


def write(data: dict, path=None) -> Path:
    target = Path(path) if path else ROOT / "docs" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(data), encoding="utf-8")
    return target
