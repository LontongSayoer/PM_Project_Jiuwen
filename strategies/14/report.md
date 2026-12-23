# QR-14: Gold/silver ratio mean-reversion (long SLV / short GLD) — FAIL

## 1. Verdict
**FAIL** (stopped early by `./desk qr stop 14`; holdout never opened). The as-proposed idea earned a 0.035 in-sample Sharpe over ~15 years — that is no edge, and 5 of 6 nearby parameter sets were negative or negligible, so there was nothing worth spending the single holdout look on.

## 2. Key numbers (in-sample, 2007-01-03 to 2021-12-14, holdout hidden from 2021-12-15)
- In-sample Sharpe: **0.035** (base, net of costs, excess of T-bills). Holdout: **not opened** (N/A).
- Annual return: **+0.83%** on 30% gross notional; annual vol **1.05%**; max drawdown **2.5%**.
- Cost drag: **~0.1%/yr** (turnover 1.7×/yr on ~3–6 bps ETF costs plus 60 bps short-borrow on the GLD leg); at **2× costs Sharpe is −0.03** — the trade loses money after any cost stress.
- Trials: **7** (1 base + 6 neighbours), one run, no parameter hunting. Neighbour Sharpes: −0.14 (lookback 120), −0.10 (lookback 250), −0.02 (z 0.5), −0.03 (z 1.5), +0.34 (max_hold 30), +0.09 (hard_stop 1.05).

## 3. Gates that failed or warned
- **Profitable at 2× costs (would fail):** in-sample stressed Sharpe −0.03 ≤ 0.
- **Holdout Sharpe (would fail by construction):** 0.035 in-sample vs the ≥0.5 bar for the holdout and ≥0.5× in-sample ratio — nowhere near.
- **Nearby parameters (would fail):** only 1/6 neighbours profitable in-sample vs the ≥60% bar.
- No look-ahead found (8 truncated-history replays clean); VIX/SPX macro cover the full test, so no macro-history warning.

## 4. What drives it
Years: the curve is flat every year — best +4.7% (2007), worst −0.8% (2021); 15 positive-ish years of sub-1% returns. Instruments: GLD and SLV are highly correlated, so the pair has ~1% net vol; the ratio rarely triggered the >MA200+1σ condition and, when it did, the mean-reversion premium was too small to cover costs. Benchmark: no SPY comparison was produced because the holdout (which reports benchmark stats) was never opened — and a flat 0.8%/yr curve needs no benchmark to read as dead.

## 5. How I changed the idea to make it testable
Essentially not at all. All proposal rules were implemented as written: R = GLD/SLV close ratio; entry VIX < 22, SPX > 200-day SMA, R > MA200 + 1σ; long SLV 15% / short GLD 15%; weekly rebalance; exits on VIX ≥ 25, R < MA200, SPX < 200-day SMA, 40-day max hold, hard stop R > 1.10× entry R; 10-day cooldown. The only adaptation is the engine's fixed convention (trades at the next close, not next open, and charges all costs) — no signal substitution was needed because VIX and SPX exist in the macro board with full history.

## 6. My view — what I'd worry about with real money
- The edge is simply not there: 15 years of flat P&L say a stretched gold/silver ratio does not reliably mean-revert once gated to risk-on regimes. The ~86 ratio of late 2026 is one observation, and it sits in the hidden holdout that I did not spend.
- Gaps and stops: silver's 2026-02-02 crash (−36% intraday) shows the hard stop can gap through in a liquidity event; stops on a ratio are stops on two thin metals at once.
- Cost reality: short-GLD borrow (60 bps) plus financing on borrowed cash eats a ~0.8%/yr idea; at 2× costs the trade is negative.
- Regime fragility: the trade only lives while VIX < 22 and SPX > 200d — exactly the melt-up regime, but silver fundamentals (UBS cut the 2026 deficit ~80%) and central-bank gold buying can keep the ratio wide for quarters. Mean-reversion is an assumption, not a law.
