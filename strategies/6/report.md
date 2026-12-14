# QR report — Strategy 6: Late-cycle credit quality spread (short HYG / long LQD)

## 1. Verdict
**FAIL** (stopped early by QR: in-sample shows no edge). The price-proxy version of the "HY OAS widens ≥15bp in 5 sessions while the quality spread stays elevated and DGS2≥4%" trigger took a position only twice in 15 years and earned essentially nothing net of costs; the OAS-based idea as proposed could not fire at all in-sample because the BAML OAS series are not available before 2023-12.

## 2. Key numbers
- Holdout Sharpe: **not opened** (stop before holdout; `./desk qr holdout` was never run).
- In-sample Sharpe (net of costs, excess of rf): **0.119** (base), neighbours 0.12–0.16.
- Annual return: **0.81%** net (mostly rf accrual while flat; trading P&L ≈ 0).
- Worst drawdown: **0.15%** (trivial — the strategy is flat ~99% of the time).
- Cost drag: negligible; annual turnover **0.05**, Sharpe at 2× stressed costs 0.096 vs 0.119 base.
- Trials: **8** (1 base + 7 neighbours; the initial OAS-based attempt failed at the loader and logged no trial).

## 3. Gates
No holdout gates ran (stop came first). Two gates would have failed/warned if reached:
- **Enough trades (min 30) — would FAIL:** only 2 position episodes in 15 years.
- **Macro history — would WARN:** BAMLH0A0HYM2 / BAMLC0A0CM only exist locally from 2023-12-13, i.e. after the in-sample window ends (2021-12-13).

## 4. What drives it
- **Years:** every in-sample trade is in Jul–Aug 2007 (early subprime stress). The DGS2≥4% front-end filter holds in-sample only during 2007, so the strategy is structurally dormant for 2008–2021. Most years' "return" is just risk-free accrual.
- **Instruments:** short HYG (10%) / long LQD (10%), 20% gross. Both episodes made a small positive pair P&L.
- **Benchmark:** SPY is irrelevant — the strategy is flat almost always.

## 5. How the idea was changed to make it testable
The proposal's OAS conditions could not be run as written: this environment's FRED endpoint returns only ~786 daily rows (2023-12-12 → 2026-12-10) for BAMLH0A0HYM2 and BAMLC0A0CM, i.e. almost entirely inside the holdout, so an OAS-based signal is all-NaN in-sample. Per instructions, I substituted price-based proxies and documented it in the signal:
- "HY OAS 5d change ≥ +15bp" → HYG 5-session return − LQD 5-session return ≤ −0.25%, calibrated on the 3-year overlap where both OAS and prices exist (median relative return on ≥15bp widen days was −0.19%).
- "quality spread ≥ 2.5%" → 60-session cumulative HYG−LQD return ≤ −1.5% (median cum return when OAS quality spread ≥2.5 was −1.7%).
- "DGS2 ≥ 4%" uses the real series (full history) unchanged, as do HYG/LQD instruments, ±10% legs, 25-day max hold, 10-day cooldown, and the HYG +2%/LQD −3% hard stops.

## 6. My view — what I'd worry about with real money
1. **The trade shorts the junk index into exactly the stress that triggers it.** A Fed pivot to cuts on recession signals would violently squeeze the short leg — the proposal's own top risk.
2. **The pair assumes IG stays contained; it didn't in 2008 or 2020.** In a systemic liquidity event, LQD falls while HYG discounts to NAV make the short expensive to cover. The one "success" (2007) is precisely the calm-before-the-storm episode this assumption breaks in.
3. **Signal density is the killer.** With the front-end filter and a widening trigger, the strategy trades a handful of times per decade; even a real edge would be unmonetizable at 10% legs after costs and borrow on HYG shorts in stress.
4. **The true OAS idea was never actually tested here** — the proxy is calibrated on 3 years and the FRED OAS series are revised data. The FAIL is on the testable translation, not on the original OAS rule.
5. **Costs are optimistic for this instrument pair:** HYG short borrow/availability and LQD bid-ask widen exactly when the signal fires.
