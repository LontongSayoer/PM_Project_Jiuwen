# QR report — Strategy 5: Turn-of-the-month SPY long (month-end liquidity premium)

## 1. Verdict
**FAIL** (stopped early, holdout never opened). The tool stored `verdict: FAIL, stopped_early: <reason>`. Why: the in-sample edge is real but too thin — net Sharpe 0.40 already misses the desk's 0.5 holdout bar and the in-sample max drawdown (21.0%) breaches the 20% cap, so the one-shot holdout was not spent.

## 2. Key numbers (in-sample 2007-01 → 2021-12, 14.9 yrs)
- Holdout Sharpe: **not opened** (holdout would need >= 0.5 while in-sample is 0.40).
- In-sample Sharpe (net, excess of T-bills): **0.40** (gross 0.49).
- Annual return: **3.5%** (gross 4.3%); annual vol 7.5%.
- Worst drawdown: **21.0%** (in-sample; exceeds the 20% cap).
- Cost drag: **0.72%/yr** (~24x capital turnover at 3bp); stressed-cost (2x) Sharpe **0.30**.
- Trials: **5** (1 base + 4 neighbours; base exit_session=3 is the best at 0.40, neighbours 0.19/0.26/0.32/0.39).

## 3. Gates
- **Fails / would fail:** Holdout Sharpe bar (in-sample 0.40 < 0.50 needed); Maximum drawdown (21.0% > 20% cap — already breached in-sample, whole-sample can only be worse).
- **Would warn:** Deflated Sharpe (5 trials, low base Sharpe).
- **Would pass:** enough trades (178 > 30); profitable at 2x costs (0.30 > 0); neighbours 4/4 profitable (≥60% required) — but all below the base, so no parameter rescue.

## 4. What drives it
- **Instruments:** SPY only. **Benchmark:** plain SPY buy-and-hold over the same window has Sharpe 0.56 / ann. return 10.5% (vol ~19%, DD 55%) — the strategy beats it on drawdown but **underperforms on Sharpe** while holding only 14% of days.
- **Years:** good in 2010 (+22%), 2020 (+19%), 2021 (+8%), 2009 (+9%), 2013 (+6%); negative in 2008 (−13%), 2011 (−4%), 2014 (−0.8%), 2016 (−3.5%), 2018 (−2.7%).
- **Mechanism check:** in-window days earn ~3.6bp/day excess vs ~0.8bp/day outside — the month-end premium is present (≈4.8x daily) but on only ~3 sessions/month it nets to a small total edge.

## 5. How the idea was made testable
Tested **as proposed** — SPY only, entry at close of last US trading day of month, exit at close of 3rd trading day of next month (4-session window). Calendar built from `data.schedule` (scheduled NYSE sessions, running past the data), never from the last data row; targets set one session before each event for the engine's next-close execution (entry target earns session E+1 first; zero target at session before exit sells at exit close). Parameters chosen from the proposal's reasoning before seeing results: `exit_session: 3`, neighbours = window-length variants 1/2/4/5. One unavoidable edge: the Oct-2012 window is skipped because the Hurricane Sandy closure sits in the schedule but not in price data (engine design). No number-hunting; the single in-sample run stands.

## 6. My view (real money)
The idea is directionally real but not investable at the desk's quality bar: it is a thin calendar beta — 3.5% a year for 21% drawdown — and it underperforms simply owning SPY on a risk-adjusted basis. Costs are the honest killer: 12 round trips a year (24x turnover) eat ~0.7%/yr and the premium's own risks (crowding/decay of the documented TOM effect, full crash exposure inside the window, December-2018/March-2020 style gaps) are uncompensated. I would not paper-trade this as-is; if revisited, it needs a better-quality signal (e.g., gated by funding stress) and a cheaper instrument (ES futures, ~2bp) — but that is a new proposal, not a fix.
