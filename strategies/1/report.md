# QR-1: Yen carry-unwind overlay (long FXY when VIX spikes)

## 1. Verdict
**FAIL** — stopped early (`./desk qr stop 1`), holdout never opened.
Why: buying the yen on VIX > 25 while USD/JPY is already falling made no money in-sample (Sharpe −0.05, +0.8%/yr at 0.5% vol), and 4 of 5 nearby parameter sets were negative or flat, so the proposed edge does not show up even before the holdout is consulted.

## 2. Key numbers
- Holdout Sharpe: **not run** (failed in-sample; holdout left unopened)
- In-sample Sharpe: **−0.048** (net of costs, excess of T-bills); at 2× costs: **−0.074**
- Annual return: **+0.77%**; annual vol **0.54%**; worst drawdown **1.88%**
- Cost drag: negligible — ~0.46 annual turnover × 3 bps one-way ≈ <0.02%/yr; the signal is unprofitable gross of costs, not killed by costs
- Trials: **6** (base + 5 neighbours; only one `run`, one `stop`, no holdout)

## 3. Gates
- Stopped before gate evaluation (no holdout gate report).
- Read-across from the run: in-sample Sharpe < 0 would fail the spirit of every profitability gate (holdout ≥ 0.5, profitable at 2× costs, deflated Sharpe); neighbour robustness weak (only 1 of 5 neighbours positive, +0.01).
- Look-ahead check: **clean** — no look-ahead found on 8 replays.

## 4. What drives it
- Instruments: FXY (long-yen ETF), USDJPY=X used as the conditioning leg (5d/20d returns); position size capped at 10% of NAV so strategy vol ≈ 0.5%, not the 5% the proposal hoped for.
- Years: 35 entries across 2007–2021. Best years 2007, 2008, 2018, 2019 (positive); 2009, 2011, 2014–2015 negative. No consistent regime edge — the classic Aug-2024-style unwind is outside the in-sample window and the earlier stress episodes (2008/2011/2020) did not translate into persistent yen gains after the VIX trigger.
- Benchmark: SPY (default template); the overlay's 0.5% vol makes it nearly cash-like, so it does not even diversify-equity work at a meaningful size.

## 5. How the idea was made testable
- Tested as proposed: entry = VIX > 25 AND USD/JPY 5-day return < −1.5%; exit = VIX < 18 OR 20-day USD/JPY return > +2.0% OR 20 sessions; 10-session cooldown; size = min(5% / 20-day realised vol of FXY, 10%).
- The position is expressed as long FXY only; USDJPY=X carries zero weight because shorting it is the same yen exposure as long FXY (holding both would double the same bet and violate the 15% gross cap). USDJPY=X drives entry/exit conditions as the proposal specifies.
- Parameters were taken verbatim from the proposal before any result; neighbours are small perturbations (VIX 30/20, exit 15/16, weaker momentum, longer hold).

## 6. My view (real money)
- The thesis is plausible but the trigger as specified is too weak: by the time VIX is > 25 and USD/JPY has already fallen 1.5% in 5 days, much of the forced-covering move is over, and entries kept riding into yen weakness once vol normalised — exactly the "bleeds carry while flat / whipsaws at 160" risk the analyst flagged.
- Even at the 15% gross cap the strategy would run at ~1.5% vol; at that size costs, slippage on FXY, and the BoJ-rate carry markup dominate. There is no sign this is a harvestable asymmetry, and the one famous unwind (Aug 2024) sits in the hidden holdout, which we correctly never used to rescue the idea.
