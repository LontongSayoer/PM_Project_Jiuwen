# QR Report — Strategy 4: Cross-asset time-series momentum (SPY/EFA/IEF/GLD/DBC/UUP/HYG)

## 1. Verdict
**FAIL** — the tool's verdict. The idea fails the Maximum-drawdown gate: the book runs at ~1.4x gross and gave back 28% (worse than the 20% ceiling), and the deflated-Sharpe warning (0.086) says the observed edge is within what 14 trials of luck would produce.

## 2. Key numbers
- Sharpe: in-sample **0.192**, holdout **0.592**, whole **0.288** (SPY benchmark 0.522).
- Annual return: in-sample 2.4%, holdout 10.2%, whole 4.3% (SPY 10.4%).
- Worst drawdown: whole **28%** (in-sample 28%, holdout 14.8%); gate ceiling was 20%.
- Cost drag: ~0.47%/yr (annual turnover 4.5x at ~1.4 average gross, 3bps ETF + 60bps short borrow).
- Trials: **14** (base + 6 neighbours; first run was a carry bug, fixed and re-run — no parameter hunting).
- Extra: walk-forward Sharpe **−0.088** (picking the best neighbour on past years would have lost money).

## 3. Gates
- **FAIL — Maximum drawdown:** 0.28 vs ≤ 0.20 required. The 150%-gross mostly-long book had 2016/2018/2020 drawdowns near −12% each; 2020 alone drove the 28% peak-to-trough.
- **WARN — Deflated Sharpe:** 0.086 vs ≥ 0.95. After adjusting for 14 trials, the probability the true Sharpe beats luck is ~9% — the edge is fragile.
- Passed: No look-ahead (clean), Holdout Sharpe 0.59 ≥ 0.5, Holdout vs in-sample 3.08 ≥ 0.5, Profitable at 2x costs (0.25 > 0), Enough trades (191 ≥ 30), Nearby parameters (all 6 profitable, share 1.0).

## 4. What drives it
- Years: the in-sample edge is concentrated in 2008 (+12%), 2013 (+19%), 2015 (+12%), 2019 (+8%); losses in 2009 (−9%), 2016 (−13%), 2018 (−8%), 2020 (−12%). The holdout strength is 2022 (+12%) and 2025 (+21%) — regime years, not steady rent.
- Instruments: the book is *mostly long* — SPY long 77% of days, plus HYG, IEF, GLD at ~1.4x gross; shorts are rare (DBC mostly). Because the 35% per-leg cap and 150% gross cap both bind, the 10% per-leg vol target is largely decorative: every leg caps out and the book is scaled to ~1.5 gross. The "short the losers" half of the idea contributes little.
- Benchmark: whole-period Sharpe 0.29 vs SPY 0.52, return 4.3% vs 10.4%, drawdown 28% vs 55%; correlation 0.03, beta 0.02. It is a low-beta diversifier, not a return generator.

## 5. Changes made to make it testable
- Execution at the **next close** (engine convention) instead of the proposal's next-day open; documented in the signal docstring.
- The 12% per-leg hard stop implemented as intra-month target-weight changes (engine trades them at the next close); stop/entry price uses the engine's execution close.
- One real bug fixed (trial 1 of 2): weights were initialized to explicit zeros, so the engine never carried positions between monthly decisions and the book held positions for one day per month. Fixed to a dense target table — mechanical, not a parameter change. No other changes; parameters were taken from the proposal's own rules before any results.

## 6. My view (real money)
Don't allocate. The whole-period Sharpe (0.29) is below buy-and-hold SPY (0.52), the deflated Sharpe says the in-sample edge is likely luck, and walk-forward is negative. In practice you'd be paying ~0.5%/yr costs plus short-borrow to run a ~1.4x gross mostly-long basket whose payoff depends on 2–3 trend years per decade. Real-money worries: (a) the premium is regime-dependent (2008/2013/2025), not steady; (b) the hard stop adds churn and costs but did not cap the 28% drawdown; (c) DBC's roll/contango bleed on the long commodity leg; (d) the short side is thin — when a real short-squeeze leg appears, the 12% stop limits that leg but the 1.5x gross amplifies the longs; (e) the 12-month "skip-last-month" momentum flips often in chop (2011–2012, 2016–2018 whipsaw losses).
