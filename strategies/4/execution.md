# Execution Review — Strategy 4: Cross-asset time-series momentum (SPY, EFA, IEF, GLD, DBC, UUP, HYG)

Agent: execution-analyst · Ref: 4 · Status: EXECUTION_QUEUED (PM override of FAIL backtest: "drawdown acceptable for demo sleeve")
Review date: 2026-12-14. Market facts dated 2026-12-14 (stockanalysis.com) and 2026-11-30 (MarketBeat/FINRA short interest).

## Verdict: CONDITIONAL

Tradable at the desk's $1M (sleeve ≈ $223,352; every leg ≈ $47.9k), subject to two conditions:
1. Broker confirms short borrow for any leg that flips short (current shorts IEF/GLD are trivial; HYG at 61.5% of float short can cost more than the assumed 60 bps in stress).
2. Account margin rules actually support a 150%-gross all-ETF book with two ~$48k ETF shorts (engine assumes a flat 50% margin per leg; Reg-T on shorts is ~150% of short value, and config margins are rough).

## Why (tool numbers + what they can't see)

- **Tool verdict CONDITIONAL** — no failures: every leg rounds to whole shares with <0.4% error, worst leg trades 0.21% of ADV (DBC $23.3M ADV vs $47.9k order), estimated margin $167k at the engine's flat-50% rule, annual cost drag 0.47% (9.9% of return), capacity $1.09M sleeve (DBC = 1% of ADV at that point). At the $1M desk the sleeve uses ~20% of capacity.
- **Liquidity at $1M: no issue.** All seven are listed mega-ETFs with no closure risk: SPY $767B AUM/ER 0.09%, EFA $76B/0.32%, IEF $45B/0.15%, GLD $126B/0.40%, HYG $17B/0.49%, DBC $1.5B/0.84%, UUP $557M/0.78%. Daily dollar volume: SPY ~$30B+, HYG ~$3.5B, GLD ~$3B, EFA ~$1.4B, IEF ~$1B, UUP ~$50M, DBC ~$23M. Worst-case share of ADV: DBC 0.21%, UUP 0.09%. Capacity is DBC-bound: the sleeve stops being clean around **~$1.1M** (DBC ≈ 1% of ADV); at a $500k sleeve DBC is ~0.5% of ADV — still fine but needs patient execution.
- **Current signal (2026-12-11 close, computed from desk price cache, 12-mo momentum skipping last month):** LONG SPY (+11.7%), EFA (+12.2%), DBC (+37.8%), UUP (+8.4%), HYG (+1.2%); SHORT IEF (−2.2%), GLD (−6.1%). Every leg caps at 35% raw weight → 21.4% each, gross 150%. The two shorts are the easy-to-borrow names; the thin-borrow names (DBC, UUP) and the heavily-shorted HYG are all long today — the worst borrow cases are not live, they are flip-risk.
- **Borrow facts (dated):** DBC short interest 1.26% of float (754,932 sh, 1.0 days to cover, FINRA 2026-11-30) → borrow clearly available at normal fee if it flips short. HYG short interest 61.5% of float ($10.6B, 3.2 days to cover, +25.7% m/m, 2026-11-30) → borrow exists (it is being shorted heavily) but fee can spike in stress; HYG borrow episodes in 2014/2021 cost multiples of 60 bps. UUP borrow not independently verified (data source blocked); small float (18.6M sh) → broker confirm. SPY/EFA/IEF/GLD are easy-to-borrow (~25–50 bps).
- **Cost assumptions (config/costs.yaml) fairness:** 3 bps one-way ETF cost is fair for SPY/EFA/IEF/GLD/HYG (spreads ~1 bp at this size), tight-but-OK for DBC (~3–4 bps), and ~2–4 bps *understated* for UUP (typical ~5–7 bps, occasional premium/discount). 60 bps/yr short borrow is fair for the current shorts and for DBC; understates HYG-in-stress. 100 bps financing over T-bills is fair-to-conservative (longs on margin; shorts actually earn the rebate). ETF expense ratios (0.09–0.84%, DBC/UUP the expensive ones) are already inside the backtested Yahoo prices — they are in the returns, not in the 0.47% drag line; do not double-count them.
- **Can a person follow it? Yes.** One monthly rebalance: compute the 7 momentum signals after the first-trading-day close, place 7 whole-share orders at the next open/close (SPY 68, EFA 485, IEF 520, GLD 140, DBC 1,666, UUP 1,585, HYG 627 ≈ $47.7–48.0k each), plus one mechanical rule intra-month (close any leg down >12% from entry at the next close). Needs ~253 trading days of closes per leg (spreadsheet/script) and a margin account; no intra-month signal changes.
- **Context, not a blocker:** the QR FAIL was about the edge (28% drawdown vs 20% gate; deflated Sharpe 0.086; walk-forward −0.088), not execution. The PM accepted the drawdown for a demo sleeve. Execution review cannot and does not repair the edge — it confirms the book can be put on and held at $1M.

## How to trade it

- Instruments and sizes at sleeve $223,352, current signal (2026-12-11 close): LONG 68 SPY, 485 EFA, 1,666 DBC, 1,585 UUP, 627 HYG; SHORT 520 IEF, 140 GLD. Gross 150%; net long ≈ +$239k, short ≈ −$96k.
- Order timing: compute momentum after the close of the first US trading day of the month; execute all 7 orders at the next day's open (proposal rule) or next close (engine convention — pick one and stay consistent); whole shares only; marketable limit orders; no slicing needed at this size (largest share of ADV is DBC at 0.21%).
- Between rebalances: hold; close any leg down >12% from entry at the next close and reopen at the next rebalance if the signal is still on.

## Conditions to meet first (most important first)

1. Broker confirms short borrow availability and fee for every leg that flips short — specifically HYG, DBC, UUP — at ≤ ~1%/yr; expect >60 bps on HYG in credit stress (61.5% float short today, 2026-11-30).
2. Confirm the account's ETF margin rules support 150% gross with two ~$48k shorts: engine uses flat 50% per leg ($167k est.); Reg-T short margin ≈ 150% of short value puts the current book near ~$263k margin. Fine inside the $1M account, but verify rather than assume (config/instruments.yaml margins are rough).
3. Re-run the signal monthly with ≥253 closes; keep the 12% stop mechanical; no intra-month discretionary changes.
4. Size stays ≤ ~$1.1M sleeve (DBC/ADV bound); at the planned $223k sleeve this is comfortable.

## Real cost vs assumed cost, and where it stops working

- Assumed (config/costs.yaml + engine): 3 bps one-way ETF trade cost; 60 bps/yr ETF short borrow; 100 bps financing over T-bills; drag 0.47%/yr at turnover 4.5x.
- Realistic all-in: ~0.5–0.7%/yr — add ~2–4 bps one-way for UUP (and ~1 bp for DBC), allow 100–300 bps annual borrow on HYG only if it flips short in stress. At holdout return ~10.2%/yr, drag is ~5–7% of return; at the whole-period return ~4.3%/yr, drag would be ~12–16% — the strategy only pays after costs in trend years.
- Stops working: sleeve > ~$1.1M (DBC leg >1% of ADV; UUP ~0.4% of ADV at that size, still OK). At the desk's $1M total with a $223k sleeve it is well inside capacity; execution cost is not the binding limit at this size — the edge (QR verdict) is.

## Sources (dated)

- stockanalysis.com ETF pages for SPY/EFA/IEF/GLD/HYG/DBC/UUP — AUM, ER, price, volume, 52-week ranges (2026-12-14, market open).
- MarketBeat/FINRA short interest: DBC 754,932 sh / 1.26% float, HYG 138.25M sh / 61.53% float (2026-11-30 report, published 2026-12-09).
- pmdesk/execution.py + sizing.py: sleeve_scale (vol/gross caps), flat-50% ETF margin, capacity = 1% of min(ADV/typical weight).
- Desk price cache (data/cache/prices/*.parquet): momentum signs as of 2026-12-11 close (computed, not quoted).
