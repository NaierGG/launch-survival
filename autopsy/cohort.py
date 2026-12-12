"""The cohort, the replay of every pool in it, and the aggregates the story is written from."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from . import lifespan
from .cg import CoinGecko, CoinGeckoError

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
CACHE = ROOT / "data" / "cache"

#: Venues that are a bonding curve rather than a pool: a token on one of these has not graduated
#: to a real market yet, so its "pool" is the launch itself.
BONDING = {"pump-fun", "meteora-dbc", "moonshot", "letsbonk-fun", "boop-fun", "believe", "bags-fm"}

DEFAULTS = {
    "network": "solana",
    "windows": {"30d": [720, 744], "7d": [168, 192]},
    "cohort_pages": 30,
    "ohlcv_pages": 6,
    "min_bars": 1,
}


def utc(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso(value):
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
    except (AttributeError, ValueError):
        return 0


def _float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def client(offline: bool = False) -> CoinGecko:
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    tier = os.environ.get("COINGECKO_TIER", "analyst").strip() or "analyst"
    return CoinGecko(api_key=key or None, tier=tier, cache_dir=CACHE, offline=offline,
                     min_interval=float(os.environ.get("COINGECKO_MIN_INTERVAL", "0") or 0) or None)


def capture(c: CoinGecko, window: str, pages: int) -> list[dict]:
    low, high = DEFAULTS["windows"][window]
    rows, page = [], 1
    while page <= pages:
        payload = c.megafilter({"networks": "solana", "pool_created_hour_min": low, "pool_created_hour_max": high,
                                "sort": "pool_created_at_desc", "page": page}, label=f"cohort {window} p{page}")
        data = payload.data.get("data") or []
        for row in data:
            a = row.get("attributes") or {}
            dex = ((row.get("relationships") or {}).get("dex") or {}).get("data") or {}
            rows.append({
                "address": a.get("address"),
                "name": a.get("name"),
                "created_at": a.get("pool_created_at"),
                "reserve_usd": _float(a.get("reserve_in_usd")),
                "volume_24h_usd": _float((a.get("volume_usd") or {}).get("h24")),
                "dex": dex.get("id"),
            })
        if len(data) < 20:
            break
        page += 1
    return rows


def bars_of(c: CoinGecko, address: str) -> list[lifespan.Bar]:
    bars, before = [], None
    for _ in range(DEFAULTS["ohlcv_pages"]):
        try:
            payload = c.ohlcv("solana", address, "hour", limit=1000, before_timestamp=before)
        except CoinGeckoError:
            break
        rows = ((payload.data.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []
        page_bars = lifespan.parse_bars(rows)
        if not page_bars:
            break
        bars = page_bars + bars
        if len(rows) < 1000:
            break
        before = min(b.ts for b in page_bars)
    seen, unique = set(), []
    for bar in sorted(bars, key=lambda b: b.ts):
        if bar.ts in seen:
            continue
        seen.add(bar.ts)
        unique.append(bar)
    return unique


def analyze(c: CoinGecko, row: dict, now: int) -> dict | None:
    address = row.get("address")
    if not address:
        return None
    bars = bars_of(c, address)
    try:
        payload = c.pool("solana", address)
        attributes = (payload.data.get("data") or {}).get("attributes") or {}
    except CoinGeckoError:
        attributes = {}
    reserve = _float(attributes.get("reserve_in_usd")) or row.get("reserve_usd") or 0.0
    born = _iso(attributes.get("pool_created_at") or row.get("created_at"))
    life = lifespan.life_of(address, row.get("name") or attributes.get("name"), row.get("dex"), born, bars, reserve, now)
    return {
        "address": address,
        "name": life.name,
        "dex": life.dex,
        "bonding_curve": life.dex in BONDING,
        "born_at": born,
        "born_iso": utc(born) if born else None,
        "bars": life.bars,
        "dead": life.dead,
        "alive_now": life.alive_now,
        "silence_hours": round(life.silence_hours, 2),
        "lifetime_hours": round(life.event_hours, 2),
        "last_trade_iso": utc(life.last_trade_ts) if life.last_trade_ts else None,
        "last_active_iso": utc(life.last_active_ts) if life.last_active_ts else None,
        "volume_total_usd": round(life.volume_total_usd, 2),
        "volume_first_hour_usd": round(life.volume_first_hour_usd, 2),
        "volume_first_day_usd": round(life.volume_first_day_usd, 2),
        "volume_first_week_usd": round(life.volume_first_week_usd, 2),
        "share_first_hour": life.volume_share(1),
        "share_first_day": life.volume_share(24),
        "share_first_week": life.volume_share(168),
        "reserve_usd": round(life.reserve_usd, 2),
        "volume_24h_usd": row.get("volume_24h_usd", 0.0),
        "links": {"geckoterminal": f"https://www.geckoterminal.com/solana/pools/{address}"},
    }


def run(c: CoinGecko, window: str = "30d", limit: int | None = None) -> dict:
    started = int(time.time())
    rows = capture(c, window, DEFAULTS["cohort_pages"])
    if limit:
        rows = rows[:limit]
    pools = []
    for index, row in enumerate(rows, 1):
        record = analyze(c, row, started)
        if record:
            pools.append(record)
        if index % 50 == 0:
            print(f"  {index}/{len(rows)} pools", flush=True)
    return build(window, rows, pools, started)


def build(window: str, rows: list[dict], pools: list[dict], started: int) -> dict:
    lives = [
        lifespan.Life(
            address=p["address"], name=p["name"], dex=p["dex"], born_at=p["born_at"], bars=p["bars"],
            first_trade_ts=p["born_at"],
            last_trade_ts=_iso(p.get("last_trade_iso") or ""),
            last_active_ts=_iso(p.get("last_active_iso") or ""),
            volume_total_usd=p["volume_total_usd"], volume_first_hour_usd=p["volume_first_hour_usd"],
            volume_first_day_usd=p["volume_first_day_usd"], volume_first_week_usd=p["volume_first_week_usd"],
            peak_bar_volume_usd=0.0, reserve_usd=p["reserve_usd"], observed_at=started,
        )
        for p in pools
    ]
    result = {
        "window": window,
        "captured_at": started,
        "captured_at_iso": utc(started),
        "cohort_size": len(rows),
        "pools": pools,
        "study": lifespan.summarize(lives),
    }
    result["study"]["by_venue"] = by_venue(pools)
    result["study"]["by_class"] = by_class(pools)
    result["study"]["graduated"] = graduation(pools)
    result["study"]["concentration"] = concentration(pools)
    result["study"]["liquidity"] = liquidity(pools)
    return result


def _agg(group: list[dict]) -> dict:
    total = sum(p["volume_total_usd"] for p in group)
    return {
        "n": len(group),
        "dead_share": round(sum(1 for p in group if p["dead"]) / len(group), 4) if group else 0.0,
        "median_lifetime_hours": lifespan._median([p["lifetime_hours"] for p in group]),
        "median_share_first_day": lifespan._median([p["share_first_day"] for p in group]),
        "median_reserve_usd": lifespan._median([p["reserve_usd"] for p in group]),
        "volume_total_usd": round(total, 2),
        "volume_share": None,
    }


def by_venue(pools: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for p in pools:
        groups.setdefault(p["dex"] or "unknown", []).append(p)
    total = sum(p["volume_total_usd"] for p in pools) or 1.0
    rows = []
    for dex, group in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        row = _agg(group)
        row["label"] = dex
        row["volume_share"] = round(row["volume_total_usd"] / total, 4)
        rows.append(row)
    return rows


def by_class(pools: list[dict]) -> list[dict]:
    rows = []
    for label, predicate in (("launchpad curve", lambda p: p["bonding_curve"]), ("real pool", lambda p: not p["bonding_curve"])):
        group = [p for p in pools if predicate(p)]
        row = _agg(group)
        row["label"] = label
        rows.append(row)
    return rows


def graduation(pools: list[dict]) -> dict:
    """How many launches ever reached a real pool. A pool still on a curve at capture never did."""
    curves = [p for p in pools if p["bonding_curve"]]
    return {
        "on_curve": len(curves),
        "real_pools": len(pools) - len(curves),
        "curve_dead_share": round(sum(1 for p in curves if p["dead"]) / len(curves), 4) if curves else None,
        "curve_median_lifetime_hours": lifespan._median([p["lifetime_hours"] for p in curves]),
    }


def concentration(pools: list[dict]) -> dict:
    """Where in a pool's life the volume actually printed."""
    with_volume = [p for p in pools if p["volume_total_usd"] > 0]
    total = sum(p["volume_total_usd"] for p in with_volume) or 1.0
    return {
        "pools_with_volume": len(with_volume),
        "median_share_first_hour": lifespan._median([p["share_first_hour"] for p in with_volume]),
        "median_share_first_day": lifespan._median([p["share_first_day"] for p in with_volume]),
        "median_share_first_week": lifespan._median([p["share_first_week"] for p in with_volume]),
        "weighted_share_first_hour": round(sum(p["volume_first_hour_usd"] for p in with_volume) / total, 4),
        "weighted_share_first_day": round(sum(p["volume_first_day_usd"] for p in with_volume) / total, 4),
        "total_volume_usd": round(total, 2),
        "share_of_cohort_in_first_day": round(sum(p["volume_first_day_usd"] for p in with_volume) / total, 4),
        "pools_half_volume_day_one": round(sum(1 for p in with_volume if (p["share_first_day"] or 0) > 0.5) / len(with_volume), 4) if with_volume else None,
        "pools_half_volume_day_one": round(
            sum(1 for p in with_volume if (p["share_first_day"] or 0) > 0.5) / len(with_volume), 4
        ) if with_volume else None,
    }


def liquidity(pools: list[dict]) -> dict:
    real = [p for p in pools if not p["bonding_curve"]]
    return {
        "pools": len(real),
        "reserve_total_usd": round(sum(p["reserve_usd"] for p in real), 2),
        "median_reserve_usd": lifespan._median([p["reserve_usd"] for p in real]),
        "with_1000_usd": sum(1 for p in real if p["reserve_usd"] >= 1000),
        "with_10000_usd": sum(1 for p in real if p["reserve_usd"] >= 10000),
        "with_100000_usd": sum(1 for p in real if p["reserve_usd"] >= 100000),
    }


def save(result: dict, name: str | None = None) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (name or f"{result['window']}.json")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load(path=None) -> dict:
    return json.loads(Path(path or OUT / "30d.json").read_text(encoding="utf-8"))
