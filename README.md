# Launch Autopsy

**What a Solana launch looks like thirty days later.**

Every pool born in one 24-hour window on Solana — launchpad curves and real liquidity pools alike —
followed from birth to age 30 days. When did it stop being a market? Where did its volume actually
print? And what is left?

The usual answer is a screenshot of the winners. This is the cohort.

| | |
|---|---|
| Live page | https://naiergg.github.io/launch-survival/ |
| Video | 2:04 walkthrough, YouTube (unlisted) — https://youtu.be/mNCbE8dqNfA |
| Track | Long Tail: Analytics, Data & Media with CoinGecko Data |
| Cohort | 496 Solana pools born 2026-11-11 15:46 → 2026-11-12 15:41 UTC, captured 30 days later |
| Method | Kaplan–Meier survival on time-to-economic-death, right-censored at capture |
| Runtime | Python 3.10+ standard library + Pillow (charts only). No key needed to rebuild the page |
| Data | CoinGecko API (Onchain / GeckoTerminal) |

---

## The finding, in four numbers

| | |
|---|---|
| **94%** | of the 496 pools no longer trade $1,000 a day. The median pool crosses that line at **14 hours** of age. |
| **67%** | of every dollar the cohort ever traded went through **ten** pools. 36% of all volume printed in a pool's first 24 hours — but the median pool did just 3.5% of its volume on day one. |
| **269** | launches never reached a real liquidity pool at all: they are still on a launchpad bonding curve a month later, and 97% of those are below the same $1k-a-day line. |
| **$1.3k** | the liquidity the median real pool holds now. Nine pools in the cohort hold $100k or more. |

The survival curve, computed with censoring rather than a cut-off, is the whole story in one line:
60% of launches are still markets at one hour old, 40% at one day, 25% at a week, 6% at thirty days.

## Quickstart

```bash
python3 -m autopsy scan        # capture a birth cohort and analyse every pool (needs a key)
python3 -m autopsy brief       # write out/story.md — the findings and a publishable thread
python3 -m autopsy charts      # write charts/*.png — four charts, attribution baked in
python3 -m autopsy page        # write docs/index.html — the page, charts and data inlined
python3 -m autopsy serve       # the page at http://127.0.0.1:8789
```

The repository ships `out/30d.json` (every pool, every fact), `charts/`, `docs/index.html` (the page
with its charts inlined) and `data/cache/` (every API response used). Re-running `scan` with the
cache present reproduces the study without touching the network.

## The four charts

`charts/` holds the analysis as images a writer can drop into a newsletter — the "media" half of
this track. Each image carries its own attribution line, so a screenshot of a chart still credits
the data.

| chart | what it shows |
|---|---|
| `1-survival.png` | Kaplan–Meier of "still trading", log age axis, censored at capture |
| `2-volume.png` | median and dollar-weighted share of lifetime volume printed in the first hour, day, week |
| `3-liquidity.png` | how many pools still hold $1k, $10k, $100k |
| `4-venues.png` | silence by venue, so a reader can see which launchpad's cohort actually survived |

### Screenshots of the live page

| | |
|---|---|
| ![The page](screenshots/01-page.png) | ![The four charts](screenshots/02-charts.png) |
| ![Survival and the loudest pools](screenshots/03-tables.png) | ![The postable thread](screenshots/04-thread.png) |

## How CoinGecko API is used

| endpoint | what the product does with it |
|---|---|
| `GET /onchain/pools/megafilter` | **the cohort**: every Solana pool whose age at capture is 720–744 hours, sorted by `pool_created_at_desc`, so nothing is ranked by current volume. Also the venue, reserve and creation time |
| `GET /onchain/networks/solana/pools/{address}` | today's reserve and creation time — the "what is left" side of every row |
| `GET /onchain/networks/solana/pools/{address}/ohlcv/hour` | the pool's hourly price and USD volume for its whole life, paged with `before_timestamp`. This is the only record of *when* a pool traded, so it is what survival, lifetime and volume concentration are all computed from |

Every response is cached with its URL and arrival time, so the shipped study replays offline.

## How Solana is used

1. **The population is Solana's.** Every row is a Solana pool address — verifiable at
   `geckoterminal.com/solana/pools/<address>` — and the venues in the cohort (pumpswap, rayduim,
   raydium-clmm, orca, meteora, and launchpad curves) are Solana programs.
2. **Launchpad curves are treated as what they are.** A pump.fun bonding curve is not a pool: it is
   the launch itself, and a token still on one thirty days after birth never graduated. Splitting
   the cohort into curve vs real pool is the difference between "a launch" and "a market", and it
   is measured from the venue, not assumed.
3. **Trading activity is read from the chain's own record of it**: the hourly bars are trades that
   settled on Solana, and a gap in the record is a gap in trading, not missing data.
4. **Every figure is checkable at the address level** — the page lists the loudest pools with their
   venue, lifetime and current reserve, so any row can be pasted into GeckoTerminal or Solscan.

## Method, and what it does not claim

- **Alive** means the pool's trailing 24-hour traded volume is at least $1,000. **Death** is the last
  hour at which that was true. A dust trade every few days does not keep a pool alive; that would be
  measuring the API's persistence, not a market.
- **Censoring.** A pool still above the line at capture has not died — we simply stopped watching.
  Kaplan–Meier keeps it in the risk set until its last observation instead of counting it as a
  survivor or a death.
- **Volume windows are anchored at birth**, so a pool that opened into silence gets the zero it
  earned rather than a mismeasured "first hour".
- **What it cannot see.** Pools CoinGecko's indexer has dropped are absent, which biases survival
  *upward*. Wrapped/stable pairs are included; they are honest members of the population, but they
  are also the pools that make the top of the volume table look calm.
- **The $1,000 line is a choice**, and it is the one number that changes the headline: at $100, more
  pools survive; at $10,000, fewer. It is in `autopsy/lifespan.py` as one constant.

## Repository layout

```
autopsy/
  cg.py        CoinGecko client: tiers, pacing, cache, provenance
  lifespan.py  the analysis: lifetimes, Kaplan–Meier, volume concentration
  cohort.py    capture, per-pool replay, aggregates
  brief.py     the findings as Markdown + a publishable thread
  charts.py    the four chart images (Pillow)
  export.py    one self-contained HTML page
  cli.py       scan | brief | charts | serve
web/index.html the page
charts/        the four exported charts
out/           the study JSON and the story
docs/index.html the page with charts inlined (GitHub Pages)
tests/         the analysis's arithmetic
```

## Tests

```bash
python3 -m unittest discover -s tests
```

They pin Kaplan–Meier against a hand-worked example (censoring included), the alive/dead boundary,
volume-window anchoring, and the concentration arithmetic.

## Attribution

Data provided by [CoinGecko](https://www.coingecko.com/en/api). On-chain data provided by
[GeckoTerminal](https://www.geckoterminal.com). The page, the story and every chart carry this line.

## What was built during the hackathon

Everything here was written during the hackathon (2026-12-12/13). The author's other entries in this
hackathon — LongTail Radar (screening) and Pool Replay (LP economics) — ask different questions of
different data; this one shares the API client with Pool Replay and nothing else.

## License

MIT — see [LICENSE](LICENSE).
