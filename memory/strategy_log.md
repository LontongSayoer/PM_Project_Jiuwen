# Strategy log

Generated from the database after every change. Do not edit by hand.

| ID | Date | Strategy | Analyst | Status | Family | Instruments | Reason |
|---|---|---|---|---|---|---|---|
| 6 | 2026-12-14 | Late-cycle credit quality spread: short high-yield vs long investment-grade when HY OAS widens faster than IG | analyst-macro | RESEARCHED | relative_value | HYG, LQD |  |
| 5 | 2026-12-14 | Turn-of-the-month SPY long: harvest the month-end liquidity premium in US large caps | analyst-equity | RESEARCHED | seasonality | SPY |  |
| 4 | 2026-12-14 | Cross-asset time-series momentum: ride 12-month trends across equities, bonds, gold, commodities, dollar and credit | analyst-systematic | LIVE | momentum | DBC, EFA, GLD, HYG, IEF, SPY, UUP | approve: demo sleeve; drawdown and deflated sharpe accepted |
| 3 | 2026-12-14 | Long TLT: buy duration on year-end funding stress plus disinflation flight to quality | analyst-macro | REJECTED | macro_regime | TLT | reject: Not enough sample size |
| 2 | 2026-12-14 | US low-vol vs high-beta style spread, entered when VIX > 20 and SPX below its 200-day | analyst-equity | REJECTED | volatility | SPHB, SPLV | reject: Relies on short regime |
| 1 | 2026-12-14 | Yen carry-unwind overlay: buy the funding currency when VIX spikes | analyst-systematic | REJECTED | volatility | FXY, USDJPY=X | reject: Too expensive |
