# CoinGecko Long Tail — Analytics, Data & Media submission

## Form fields

**Project name**
```
Launch Autopsy
```

**One-liner**
```
Every Solana pool born on one day, followed to age 30 days: Kaplan–Meier survival on when it stopped being a market, where its volume actually printed, and what is left.
```

**Description**
```
Ninety-four percent of the pools born on a single day of Solana launches no longer trade $1,000 a day
thirty days later. The median one crosses that line at fourteen hours of age.

Launch Autopsy takes a birth cohort — every pool CoinGecko still indexes from one 24-hour window,
496 of them — and follows all of them, launchpad bonding curves included. No ranking by current
volume, no survivors' board: the cohort is defined by *when the pool was born*, and the pools that
died are the point.

Three questions, answered on the same population:

1. SURVIVAL. When did each pool stop being usable? "Alive" means trailing 24-hour traded volume of at
   least $1,000 — a pool kept warm by a dust trade every few days is a memorial, not a market. The
   last hour above that line is the death; pools still above it at capture are right-censored, so
   Kaplan–Meier gives the curve instead of a cut-off pretending to be one. 60% are still markets at
   one hour of age, 40% at a day, 25% at a week, 6% at thirty days.

2. WHERE THE VOLUME WENT. 67% of every dollar this cohort ever traded went through ten pools. Across
   the cohort, 36% of all volume printed in a pool's first 24 hours — but the median pool did only
   3.5% of its lifetime volume on day one, and just 14% of pools did half their volume there. The
   launch-day pump is ten names, not the shape of a launch. Windows are anchored at the pool's birth,
   so a pool that opened into silence gets the zero it earned.

3. WHAT IS LEFT. 269 of the 496 launches never reached a real liquidity pool at all — they are still
   sitting on a launchpad bonding curve a month later, and 97% of those are below the same $1k-a-day
   line. Among the 227 real pools, the median holds $1,300; nine hold $100,000 or more.

Media, not just numbers: the analysis ships as four chart images with the attribution line inside the
image (drop-in for a newsletter, a shot of a chart still credits the data), a page that carries the
same charts and the tables behind them, and a ready-to-post thread generated from the numbers.

Everything is reproducible from shipped data: out/30d.json holds every pool and every figure,
data/cache holds every response, and python3 -m autopsy brief rebuilds the story from the JSON.

Data provided by CoinGecko (Onchain / GeckoTerminal).
```

**GitHub**
```
https://github.com/NaierGG/launch-survival
```

**Live app / page**
```
https://naiergg.github.io/launch-survival/         (GitHub Pages, /docs)
```

**Video** — 2:04, captions burned in; unlisted on the channel (no public post)
```
https://youtu.be/mNCbE8dqNfA
```

**Track** — `Long Tail: Analytics, Data & Media with Coingecko Data`

---

## Requirement checklist

| requirement | state |
|---|---|
| works end to end, README enough to run | ✅ `scan` (key) → `brief` / `charts` / `serve`; shipped JSON + cache replays |
| CoinGecko API core | ✅ cohort from `pools/megafilter` age window; every lifetime and volume figure from pool OHLCV; reserves from the pool endpoint |
| Solana used meaningfully | ✅ the population is Solana pools; launchpad curves vs real pools split by venue (a bonding curve is the launch, not a market); every row verifiable at its Solana address |
| README sections | ✅ "How CoinGecko API is used", "How Solana is used" |
| 2–4 screenshots / shareable visuals | ✅ four chart PNGs in `charts/`, attribution inside each image |
| attribution wherever data is shown | ✅ page, story, every chart, thread |
| demo video ≤3 min | ✅ 2:04, unlisted YouTube — https://youtu.be/mNCbE8dqNfA |
| one project, one track | ✅ separate repo and question; shares only the API client with Pool Replay |
