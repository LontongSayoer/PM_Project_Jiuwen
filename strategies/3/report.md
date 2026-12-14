# QR report — Strategy 3: Long TLT on funding stress + disinflation flight to quality

## 1. Verdict
**FAIL** (from `./desk qr stop 3`, stopped early on the in-sample run; holdout never opened).
Why: the proposed triple-gate (DFF +10bp spike, VIX≥20, 10y breakevens ≤2.20) fires only ~once a year and the DFF spike almost always reverts within 1–3 days, so the "stress normalised" exit closes the position before the flight-to-quality move pays; the result is a Sharpe of 0.24 with 9 trades in 15 years — no edge, and it could never clear the 30-trade minimum.

## 2. Key numbers (in-sample 2007-01-03 → 2021-12-10, 14.93y)
- Holdout Sharpe: **not run** (stopped early, holdout 2021-12-13+ stayed unopened).
- In-sample Sharpe (excess of T-bills, net of costs): **0.24**; stressed-cost Sharpe (2× costs): 0.218.
- Annual return: **+0.88%**; annual vol 0.33%; worst drawdown **-0.57%**.
- Cost drag: **~0.01%/yr** (trades rarely; turnover 0.24/yr) — costs are not the problem.
- Trials: **6** (1 base + 5 neighbours); neighbour Sharpes 0.07 / 0.30 / 0.07 / 0.24 / 0.24 — all near zero.
- 9 entries in-sample (12 in the full 2007–2026 window).

## 3. Gates
Stopped before the holdout gates ran; the in-sample facts already fail them:
- **Enough trades (fail)**: 9 entries in 15 years << required 30 — the entry rule itself can never meet this bar (12 entries in 20 years of history).
- **Holdout Sharpe (almost certainly fail)**: in-sample 0.24 vs 0.50 required, so the holdout had no realistic chance; it was not opened.
- **Nearby parameters (would pass)**: 5/5 neighbours positive but all ≈0.07–0.30 — "robust" only in being consistently weak.
- **Look-ahead**: none found. No other gates were evaluated.

## 4. What drives it
All return comes from TLT at 20% NAV, triggered by DFF/VIX/T10YIE. The 12 lifetime trades cluster in real stress: 2007-08/09 subprime, 2008-09/10/11 crisis, 2015-12 Fed lift-off, 2018-03/12, 2022-12 (worst: −4.9%), 2023-03 banking stress (+2.3%), and the 2026-12 episode that motivated the proposal. Winners (2008-11 +3.1%, 2018-03 +2.0%, 2023-03 +2.3%) are real but small; losers (2022-12 −4.9%, 2008-10 −1.4%, 2015-12 −0.7%, 2018-12 −0.5%) roughly cancel them. Benchmark SPY over the same window: +10.5%/yr, Sharpe 0.557 — the strategy adds nothing above cash on an absolute or relative basis.

## 5. How the idea was changed to make it testable
Almost not at all — tested as proposed. The engine's contract (decide at close, fill at next close) replaced the proposal's "next open"; the weekly rebalance to 20% notional is implemented via `rebalance: weekly`; the 5% hard stop uses the entry-decision close as reference. Macro ids used are exactly DFF, VIX, T10YIE with their published (lagged) values. No parameter was tuned to improve the result; the 5 neighbours are nearby values chosen before any run.

## 6. My view for real money
The idea's mechanism is real — funding spikes and flight-to-quality rallies exist — but the rule as written is untradeable: the entry gate fires too rarely to build any track record, and the exit rule (exit the moment DFF's change turns negative) sells the very spike that motivated the trade, so you systematically exit before the payoff. The 2026-12 "why now" is a single observation, not evidence of repeatable edge. With real money I would also worry that at 20% NAV the P&L is negligible (0.3% vol), a 5% TLT stop is only ~30bp of yield move and will clip you in choppy markets, and any attempt to fix this (looser entry, slower exit, year-end calendar filter) is curve-fitting a handful of trades — which is exactly what this backtest cannot support.
