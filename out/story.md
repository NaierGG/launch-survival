# Launch Autopsy — what a Solana launch looks like after 30 days

Birth cohort: every pool created on Solana between 2026-11-12 15:41 and 2026-11-11 15:46 UTC, captured 2026-12-12T16:32:29Z. 496 pools, every venue included — bonding curves and real pools alike.

## What the data says

- **94% of the 496 pools born that day no longer trade $1,000 in a day.** Measured from birth to the last day its trailing 24-hour volume was above that line, the median pool lived 14h — and half the pools that died were already below it at 12h.
- **The volume is not spread across the cohort; it is ten pools.** 67% of every dollar these pools ever traded went through ten of them. Across the cohort 36% of all volume printed in a pool's first 24 hours — but the median pool did only 3.5% of its lifetime volume on day one, and just 14% of pools did half their volume there. The launch-day pump is a handful of names, not the shape of a launch.
- **269 of the 496 launches never reached a real liquidity pool at all** — they are still sitting on a launchpad's bonding curve a month later, where 97% no longer trade $1k a day either. Graduation is the first filter, and most launches do not pass it.
- **What is left is small, and lopsided.** The 227 real pools hold $3.07B between them — a handful of deep pools plus dust: 25 hold at least $10k, only 9 hold $100k, and the median real pool holds $1.3k. The cohort traded $198.96M in its life.

## Survival of a launch

| age | still trading |
|---|---|
| 1h | 59.7% |
| 6h | 56.2% |
| 24h | 39.5% |
| 3.0d | 28.6% |
| 7.0d | 25.4% |
| 14.0d | 17.7% |
| 30.0d | 6.0% |

Kaplan–Meier on time to economic death: the last day the pool's trailing 24-hour volume was ≥$1,000. Pools still above that line at capture are censored at their age, not counted as survivors.

## Where the volume printed

| window | median share of a pool's lifetime volume | share of the cohort's total |
|---|---|---|
| first hour | 0% | 12% |
| first day | 3% | 36% |
| first week | 14% | — |

## Launchpad curve vs real pool

| population | pools | silent | median lifetime | median first-day share |
|---|---|---|---|---|
| launchpad curve | 269 | 97% | 0h | 0% |
| real pool | 227 | 90% | 38h | 10% |

## By venue

| venue | pools | silent | median lifetime | share of cohort volume |
|---|---|---|---|---|
| pump-fun | 267 | 98% | 0h | 3% |
| pumpswap | 146 | 94% | 31h | 68% |
| raydium | 28 | 96% | 0h | 2% |
| meteora-damm-v2 | 18 | 100% | 5h | 2% |
| raydium-clmm | 10 | 50% | 26.8d | 14% |
| meteora | 8 | 38% | 29.5d | 7% |
| orca | 7 | 57% | 29.2d | 4% |
| raydium-launchlab | 5 | 100% | 1h | 0% |
| stonkfun | 4 | 100% | 32h | 0% |
| meteora-dbc | 2 | 50% | 29.4d | 0% |
| manifest | 1 | 100% | 2.6d | 0% |

## Method, and what it does not claim

A pool is **alive** while its trailing 24-hour traded volume is at least $1,000; its **death** is the last hour at which that was true. The bar record is hourly bars with a trade and their USD volume, so a gap in the record is a gap in trading, not missing data. Pools still alive at capture are right-censored: Kaplan–Meier keeps them in the risk set until the observation point instead of counting them as survivors or as deaths. Volume windows are anchored at the pool's birth, so a pool that opened into silence gets the zero it earned.

Data provided by [CoinGecko](https://www.coingecko.com/en/api) (Onchain / GeckoTerminal).


# Publishable thread

1. 496 Solana pools were born on one day. We looked at all of them 30 days later.
2. 94% no longer trade $1,000 a day. The median pool crosses that line at age 14h.
3. 67% of all the volume this cohort ever traded went through 10 pools.
4. 36% of it printed in a pool's first 24 hours — but the median pool did just 3.5% of its volume on day one.
5. 269 launches never left the bonding curve at all. 97% of those are below the line too.
6. What's left: $3.07B of liquidity across 227 pools. The median real pool holds $1.3k.
7. A launch is not a market with a long tail. It is ten markets and a lot of silence.
8. Data: CoinGecko Onchain / GeckoTerminal · method and code: github.com/NaierGG/launch-survival
