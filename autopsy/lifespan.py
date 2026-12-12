"""How long does a Solana launch live, and where does its volume go?

This module is the analysis half of the study, and it answers three questions with one dataset:

1. **Survival.** For every pool born in a 24-hour window, when did it stop trading? A pool that is
   still trading at capture is *right-censored*: it has not failed yet, we just stopped watching.
   Kaplan–Meier handles that honestly — dropping censored pools would bias every lifetime up,
   counting them as failures would bias it down.

2. **Volume concentration.** What share of a pool's lifetime traded volume printed in its first
   hour, day, and week? A pool whose volume is 96% launch-day is not a market after day one, and
   that changes what any "24h volume" number means.

3. **Liquidity.** How much of the liquidity a pool ever held is still there, in dollars, across
   the whole cohort — not the median pool's percentage, but the dollars that existed and the
   dollars that are left.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass

#: The threshold that separates a market from a memorial: a pool with less than this much traded
#: volume in a day is not somewhere a position can be entered or exited. "Death" is the moment the
#: pool's trailing 24-hour volume falls below it, not the moment its last dust trade prints — dust
#: trades keep a dead pool looking alive forever.
ALIVE_VOLUME_USD = 1_000.0
#: How far back the trailing volume looks.
TRAILING_HOURS = 24


@dataclass(frozen=True)
class Bar:
    ts: int
    close: float
    volume_usd: float


def parse_bars(rows: list) -> list[Bar]:
    bars: list[Bar] = []
    for row in rows or []:
        try:
            ts, close, volume = int(row[0]), float(row[4]), float(row[5])
        except (TypeError, ValueError, IndexError):
            continue
        if close <= 0:
            continue
        bars.append(Bar(ts=ts, close=close, volume_usd=max(volume, 0.0)))
    bars.sort(key=lambda b: b.ts)
    return bars


@dataclass
class Life:
    """One pool's lifetime, reduced to what the survival and concentration questions need."""

    address: str
    name: str | None
    dex: str | None
    born_at: int
    bars: int
    first_trade_ts: int | None
    last_trade_ts: int | None
    volume_total_usd: float
    volume_first_hour_usd: float
    volume_first_day_usd: float
    volume_first_week_usd: float
    peak_bar_volume_usd: float
    reserve_usd: float
    observed_at: int

    @property
    def age_hours(self) -> float:
        return max((self.observed_at - self.born_at) / 3600.0, 0.0)

    #: Last bar at which the pool's trailing 24h volume was still at or above the threshold.
    last_active_ts: int | None = None

    @property
    def age_hours_of(self) -> float:
        return max((self.observed_at - self.born_at) / 3600.0, 0.0)

    @property
    def silence_hours(self) -> float:
        if self.last_trade_ts is None:
            return self.age_hours
        return max((self.observed_at - self.last_trade_ts) / 3600.0, 0.0)

    @property
    def alive_now(self) -> bool:
        """Still a market at capture: trailing volume over the last day is above the threshold."""
        if self.last_active_ts is None:
            return False
        return (self.observed_at - self.last_active_ts) <= TRAILING_HOURS * 3600

    @property
    def dead(self) -> bool:
        return not self.alive_now

    @property
    def event_hours(self) -> float:
        """Time from birth to economic death (or to capture, for a pool still alive)."""
        if self.last_active_ts is None:
            return 0.0
        return max((self.last_active_ts - self.born_at) / 3600.0, 0.0)

    def volume_share(self, horizon_hours: float) -> float | None:
        if self.volume_total_usd <= 0:
            return None
        if horizon_hours <= 1:
            part = self.volume_first_hour_usd
        elif horizon_hours <= 24:
            part = self.volume_first_day_usd
        else:
            part = self.volume_first_week_usd
        return part / self.volume_total_usd


def last_active_ts(bars: list[Bar], threshold: float = ALIVE_VOLUME_USD) -> int | None:
    """The last bar whose trailing 24-hour volume was still at or above `threshold`."""
    if not bars:
        return None
    window = TRAILING_HOURS * 3600
    active = None
    start = 0
    running = 0.0
    for index, bar in enumerate(bars):
        running += bar.volume_usd
        while bars[start].ts <= bar.ts - window:
            running -= bars[start].volume_usd
            start += 1
        if running >= threshold:
            active = bar.ts
    return active


def life_of(address: str, name: str | None, dex: str | None, born_at: int, bars: list[Bar], reserve_usd: float, observed_at: int) -> Life:
    """Reduce a pool's bars to its lifetime facts. Bars are the only record of when it traded."""
    hour = 3600
    first = bars[0].ts if bars else None
    last = bars[-1].ts if bars else None
    total = sum(b.volume_usd for b in bars)
    return Life(
        address=address,
        name=name,
        dex=dex,
        born_at=born_at,
        bars=len(bars),
        first_trade_ts=first,
        last_trade_ts=last,
        volume_total_usd=total,
        # Every window is anchored at birth, not at the first bar: a pool that sat idle for a day
        # and then traded did not launch a day late, it launched into silence.
        volume_first_hour_usd=sum(b.volume_usd for b in bars if born_at <= b.ts < born_at + hour),
        volume_first_day_usd=sum(b.volume_usd for b in bars if born_at <= b.ts < born_at + 24 * hour),
        volume_first_week_usd=sum(b.volume_usd for b in bars if born_at <= b.ts < born_at + 7 * 24 * hour),
        peak_bar_volume_usd=max((b.volume_usd for b in bars), default=0.0),
        reserve_usd=reserve_usd,
        observed_at=observed_at,
        last_active_ts=last_active_ts(bars),
    )


def kaplan_meier(lives: list[Life], horizons_hours: list[float]) -> list[dict]:
    """Survival of "still trading" over time, with right-censoring at the observation point.

    The event is *the last trade*, measured from birth. A pool still trading inside the silence
    window has not failed yet: it contributes its observed time and then leaves the risk set.
    """
    # Each pool contributes (time, failed?) where time is hours from birth. A pool still alive at
    # capture is censored at its age: it has not failed yet, we just stopped watching.
    events = []
    for life in lives:
        if life.dead:
            events.append((max(life.event_hours, 0.0), 1))
        else:
            events.append((max(life.age_hours, 0.0), 0))
    events.sort()
    n = len(events)
    survival = 1.0
    curve = []
    at_risk = n
    index = 0
    by_time: dict[float, list[int]] = {}
    for time, failed in events:
        by_time.setdefault(round(time, 3), []).append(failed)
    for time in sorted(by_time):
        deaths = sum(by_time[time])
        censored = len(by_time[time]) - deaths
        if at_risk > 0 and deaths:
            survival *= 1.0 - deaths / at_risk
        curve.append({"hours": time, "survival": round(survival, 6), "at_risk": at_risk, "deaths": deaths, "censored": censored})
        at_risk -= deaths + censored
    # Points at the requested horizons, carried forward from the step curve.
    out = []
    for horizon in horizons_hours:
        value = 1.0
        for point in curve:
            if point["hours"] <= horizon:
                value = point["survival"]
            else:
                break
        out.append({"hours": horizon, "survival": value})
    return out


def _median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 4) if values else None


def summarize(lives: list[Life]) -> dict:
    dead = [l for l in lives if l.dead]
    alive = [l for l in lives if not l.dead]
    total_volume = sum(l.volume_total_usd for l in lives)
    total_reserve = sum(l.reserve_usd for l in lives)
    km = kaplan_meier(lives, [1, 6, 24, 72, 168, 336, 720])
    return {
        "pools": len(lives),
        "dead": len(dead),
        "alive": len(alive),
        "dead_share": round(len(dead) / len(lives), 4) if lives else 0.0,
        "median_lifetime_hours": _median([l.event_hours for l in lives]),
        "median_dead_lifetime_hours": _median([l.event_hours for l in dead]),
        "median_bars": _median([l.bars for l in lives]),
        "total_volume_usd": total_volume,
        "total_reserve_usd": total_reserve,
        "volume_share_first_hour": _median([l.volume_share(1) for l in lives]),
        "volume_share_first_day": _median([l.volume_share(24) for l in lives]),
        "volume_share_first_week": _median([l.volume_share(168) for l in lives]),
        "volume_share_first_day_weighted": (
            round(sum(l.volume_first_day_usd for l in lives) / total_volume, 4) if total_volume else None
        ),
        "volume_share_first_hour_weighted": (
            round(sum(l.volume_first_hour_usd for l in lives) / total_volume, 4) if total_volume else None
        ),
        "km": km,
    }
