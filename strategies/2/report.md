# QR report — Strategy 2: US low-vol vs high-beta style spread (VIX>20 / SPX<200d)

## 1. Verdict
FAIL (tool verdict: `"verdict": "FAIL"`, stopped early — the holdout was never opened). The elevated-volatility low-vol/high-beta spread earns only a 0.26 in-sample Sharpe with a 1.3% annual return at under 2% vol, so there is no economically meaningful edge and the one holdout look is preserved for the PM.

## 2. Key numbers
- Holdout: not opened (research stopped on in-sample evidence).
- In-sample (2007-2021; tradable 2011-2021): Sharpe (net, excess of T-bills) **0.264**; annual return **1.26%** (mostly T-bill carry while flat); annual vol 1.78%; worst drawdown 3.3%; 44 entries; annual turnover 3.05.
- Cost drag: ~0.1%/yr — Sharpe falls from 0.264 to 0.207 when all costs are doubled (tool's 2x stress).
- Trials: 1 run, 7 logged trials (base + 6 neighbours), 0 code changes after the first run.

## 3. Gates
No holdout gates were opened (stopped early). The in-sample evidence already misses the desk's own bar: in-sample Sharpe 0.26 is far below the 0.5 holdout-Sharpe gate; deflated Sharpe after 7 trials would be near zero (would warn); the other gates would have passed (lookahead clean, 44 entries ≥ 30 trades, 6/6 neighbours profitable). Meaning for the PM: the idea fails the desk's profitability standard before the hidden sample is even touched.

## 4. What drives it
The thin edge comes from a few short regimes: 2011 (Aug vol spike), 2016 (Jan/Feb), 2018 (Q4), each worth +0.5-5% net. 2020 COVID added ~0.0% — the initial crash hit both legs and the V-shaped recovery crushed the short SPHB leg before exits fired. 2014 was the only tradable losing year (-0.5%). The book sits in T-bills most of the time (VIX>20 with SPX below its 200-day is rare), so annual vol is only ~1.8% and the 150% gross cap rarely binds. As a spread it has low correlation with SPY, but SPY's raw return dwarfs it.

## 5. How I changed the idea to make it testable
No change to the idea's rules; they were implemented literally: entry VIX>20 and SPX<200d SMA; exit on VIX<16 for 3 sessions or SPX reclaiming the SMA; hard stop when SPLV/SPHB breaks its 20-day low; 10-session re-entry ban; per-leg 10% vol target on 20-day vol; Friday rebalance; gross capped at 150% by the mandate. Three implementation notes: (a) VIX and SPX come from the desk's macro series (ids VIX, SPX); (b) "dollar-neutral" and "each leg at 10% vol" conflict when SPLV/SPHB vols differ, so the explicit sizing rule (10% per leg) was used, leaving a slight net-long SPLV tilt; (c) SPLV/SPHB exist only from May 2011, so 2008-2010 regimes were never tradable and show as cash.

## 6. My view — real-money worries
(1) A 0.26 Sharpe is statistically indistinguishable from noise after ~44 regime trades, and a 1.3% net return would be eaten by borrow (60bps on the short leg), turnover and implementation shortfall in live trading. (2) 2020 is the risk that matters: crash + V-recovery loses on both legs, and the exits fire after the damage; the 20-day-low stop locks in losses exactly in those regimes. (3) The short SPHB leg is unhedged against a melt-up — the proposal's own top risk — and the slight net-long SPLV tilt means the book is not truly market-neutral. (4) The result rests on a handful of favourable regime windows; I would not allocate to it.
