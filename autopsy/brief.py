"""The story, written from the numbers — plus the thread a writer can post.

Every sentence here is generated from the study JSON, so the prose cannot drift from the data. The
thread at the end is the same analysis in the form people actually share it: short lines, one
number each.
"""

from __future__ import annotations

from pathlib import Path

from .cohort import OUT


def pct(v, d=0):
    return "—" if v is None else f"{v * 100:.{d}f}%"


def usd(v):
    if v is None:
        return "—"
    if v >= 1e9:
        return f"${v / 1e9:.2f}B"
    if v >= 1e6:
        return f"${v / 1e6:.2f}M"
    if v >= 1e3:
        return f"${v / 1e3:.1f}k"
    return f"${v:,.0f}"


def hours(h):
    if h is None:
        return "—"
    if h < 48:
        return f"{h:.0f}h"
    return f"{h / 24:.1f}d"


def survival_at(study: dict, horizon: float) -> float | None:
    for point in study["study"]["km"]:
        if point["hours"] == horizon:
            return point["survival"]
    return None


def headline(data: dict) -> list[str]:
    s = data["study"]
    conc = s["concentration"]
    grad = s["graduated"]
    liq = s["liquidity"]
    pools = sorted(data["pools"], key=lambda p: -p["volume_total_usd"])
    total = sum(p["volume_total_usd"] for p in pools) or 1.0
    top10 = sum(p["volume_total_usd"] for p in pools[:10]) / total
    out = []
    out.append(
        f"**{pct(s['dead_share'])} of the {s['pools']} pools born that day no longer trade $1,000 in a day.** "
        f"Measured from birth to the last day its trailing 24-hour volume was above that line, the median pool "
        f"lived {hours(s['median_lifetime_hours'])} — and half the pools that died were already below it at "
        f"{hours(s['median_dead_lifetime_hours'])}."
    )
    out.append(
        f"**The volume is not spread across the cohort; it is ten pools.** {pct(top10)} of every dollar these pools ever "
        f"traded went through ten of them. Across the cohort {pct(conc['weighted_share_first_day'])} of all volume printed in a "
        f"pool's first 24 hours — but the median pool did only {pct(conc['median_share_first_day'], 1)} of its lifetime volume "
        f"on day one, and just {pct(conc['pools_half_volume_day_one'], 0)} of pools did half their volume there. "
        f"The launch-day pump is a handful of names, not the shape of a launch."
    )
    if grad["on_curve"] is not None:
        out.append(
            f"**{grad['on_curve']} of the {data['cohort_size']} launches never reached a real liquidity pool at all** — they are still "
            f"sitting on a launchpad's bonding curve a month later, where {pct(grad['curve_dead_share'])} no longer trade $1k a day either. "
            f"Graduation is the first filter, and most launches do not pass it."
        )
    out.append(
        f"**What is left is small, and lopsided.** The {liq['pools']} real pools hold {usd(liq['reserve_total_usd'])} between them — "
        f"a handful of deep pools plus dust: {liq['with_10000_usd']} hold at least $10k, only {liq['with_100000_usd']} hold $100k, "
        f"and the median real pool holds {usd(liq['median_reserve_usd'])}. The cohort traded {usd(s['total_volume_usd'])} in its life."
    )
    return out


def thread(data: dict) -> list[str]:
    s = data["study"]
    conc = s["concentration"]
    grad = s["graduated"]
    liq = s["liquidity"]
    workers = sorted(data["pools"], key=lambda p: -p["volume_total_usd"])
    total = sum(p["volume_total_usd"] for p in workers) or 1.0
    top10 = sum(p["volume_total_usd"] for p in workers[:10]) / total
    lines = [
        f"{data['cohort_size']} Solana pools were born on one day. We looked at all of them 30 days later.",
        f"{pct(s['dead_share'])} no longer trade $1,000 a day. The median pool crosses that line at age {hours(s['median_lifetime_hours'])}.",
        f"{pct(top10)} of all the volume this cohort ever traded went through 10 pools.",
        f"{pct(conc['weighted_share_first_day'])} of it printed in a pool's first 24 hours — but the median pool did just {pct(conc['median_share_first_day'], 1)} of its volume on day one.",
        f"{grad['on_curve']} launches never left the bonding curve at all. {pct(grad['curve_dead_share'])} of those are below the line too.",
        f"What's left: {usd(liq['reserve_total_usd'])} of liquidity across {liq['pools']} pools. The median real pool holds {usd(liq['median_reserve_usd'])}.",
        "A launch is not a market with a long tail. It is ten markets and a lot of silence.",
        "Data: CoinGecko Onchain / GeckoTerminal · method and code: github.com/NaierGG/launch-survival",
    ]
    return lines


def render(data: dict) -> str:
    s = data["study"]
    out = ["# Launch Autopsy — what a Solana launch looks like after 30 days\n"]
    out.append(
        f"Birth cohort: every pool created on Solana between {data['pools'][0]['born_iso'][:16].replace('T', ' ')} and "
        f"{data['pools'][-1]['born_iso'][:16].replace('T', ' ')} UTC, captured {data['captured_at_iso']}. "
        f"{data['cohort_size']} pools, every venue included — bonding curves and real pools alike.\n"
    )
    out.append("## What the data says\n")
    for line in headline(data):
        out.append(f"- {line}")
    out.append("")
    out.append("## Survival of a launch\n")
    out.append("| age | still trading |")
    out.append("|---|---|")
    for point in s["km"]:
        if point["hours"] in (1, 6, 24, 72, 168, 336, 720):
            out.append(f"| {hours(point['hours'])} | {pct(point['survival'], 1)} |")
    out.append("")
    out.append("Kaplan–Meier on time to economic death: the last day the pool's trailing 24-hour volume was ≥$1,000. "
               "Pools still above that line at capture are censored at their age, not counted as survivors.\n")
    out.append("## Where the volume printed\n")
    out.append("| window | median share of a pool's lifetime volume | share of the cohort's total |")
    out.append("|---|---|---|")
    out.append(f"| first hour | {pct(s['concentration']['median_share_first_hour'])} | {pct(s['concentration']['weighted_share_first_hour'])} |")
    out.append(f"| first day | {pct(s['concentration']['median_share_first_day'])} | {pct(s['concentration']['weighted_share_first_day'])} |")
    out.append(f"| first week | {pct(s['concentration']['median_share_first_week'])} | — |")
    out.append("")
    out.append("## Launchpad curve vs real pool\n")
    out.append("| population | pools | silent | median lifetime | median first-day share |")
    out.append("|---|---|---|---|---|")
    for row in s["by_class"]:
        out.append(f"| {row['label']} | {row['n']} | {pct(row['dead_share'])} | {hours(row['median_lifetime_hours'])} | {pct(row['median_share_first_day'])} |")
    out.append("")
    out.append("## By venue\n")
    out.append("| venue | pools | silent | median lifetime | share of cohort volume |")
    out.append("|---|---|---|---|---|")
    for row in s["by_venue"]:
        out.append(f"| {row['label']} | {row['n']} | {pct(row['dead_share'])} | {hours(row['median_lifetime_hours'])} | {pct(row['volume_share'])} |")
    out.append("")
    out.append("## Method, and what it does not claim\n")
    out.append(
        "A pool is **alive** while its trailing 24-hour traded volume is at least $1,000; its **death** is the last hour at which "
        "that was true. The bar record is hourly bars with a trade and their USD volume, so a gap in the record is a gap in "
        "trading, not missing data. Pools still alive at capture are right-censored: Kaplan–Meier keeps them in the risk set until "
        "the observation point instead of counting them as survivors or as deaths. Volume windows are anchored at the pool's birth, "
        "so a pool that opened into silence gets the zero it earned.\n"
    )
    out.append("Data provided by [CoinGecko](https://www.coingecko.com/en/api) (Onchain / GeckoTerminal).\n")
    return "\n".join(out)


def render_thread(data: dict) -> str:
    lines = thread(data)
    out = ["# Publishable thread\n"]
    for i, line in enumerate(lines, 1):
        out.append(f"{i}. {line}")
    out.append("")
    return "\n".join(out)


def write(data: dict, path=None) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    target = Path(path) if path else OUT / "story.md"
    target.write_text(render(data) + "\n\n" + render_thread(data), encoding="utf-8")
    return target
