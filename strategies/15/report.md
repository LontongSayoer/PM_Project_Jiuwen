# QR report — Strategy 15: Small-cap value catch-up (long IWN / short IWO)

## 1. Verdict
**FAIL** (stopped early by QR: in-sample shows no edge; `./desk qr stop 15`). The triple gate (NFCI < −0.20, T10Y2Y > 0.00, IWO−IWN 60-day extension > +8%) fired only 10 times in 15 years, and the base run was flat-to-negative (Sharpe −0.013, 0.7%/yr) — the regime filter is so restrictive it rarely trades, and when it does the value/growth pair shows no catch-up edge.

## 2. Key numbers
- Holdout: **not opened** (stop before holdout; the once-only `./desk qr holdout` was never run).
- In-sample Sharpe (net of costs, excess of rf): **−0.013** (base), neighbours −0.24…+0.45 (only 1 of 6 clearly positive: ext_lookback 40 → 0.452).
- Annual return: **+0.74%** net; annual vol 2.37%.
- Worst drawdown: **7.6%**.
- Cost drag: modest — annual turnover **1.09**, Sharpe at 2× stressed costs **−0.033** vs −0.013 base (trading P&L ≈ 0 either way).
- Trials: **7** (1 base + 6 neighbours); 10 position episodes in-sample.

## 3. Gates
No holdout gates ran (stop came first). Look-ahead replay: **none found** (clean signal). Gates that would have mattered if reached:
- **Enough trades (min 30) — would FAIL:** 10 entries in 15 years.
- **Macro history — would WARN:** NFCI/T10Y2Y are FRED revised series, not first releases; both cover the full window, so only the "Revised data" warning applies.
- **Profitable at 2× costs — would FAIL/warn:** stressed Sharpe −0.033 < 0.

## 4. What drives it
- **Years:** activity is concentrated in 2007 (+6.7%), 2018 (+1.95%), 2019 (+3.6%), 2017 (+0.9%); 2020 is the big loss (−4.1%) — the loose-conditions/positive-curve regime was exactly the melt-up that crushed the short-IWO leg. Most other years the strategy sits flat (risk-free accrual only).
- **Instruments:** long IWN 75% / short IWO 75% (gross 150%, weekly rebalance). The pair itself moved little; the strategy's P&L is dominated by a handful of episodes.
- **Benchmark:** SPY comparison is moot — the strategy is flat most of the time.

## 5. How the idea was changed to make it testable
Almost none. The proposal's rules were implemented as written: NFCI gate (published, 7-day lag) and T10Y2Y gate (1-day lag) from `data.macro`, IWN/IWO 60-day return extension > +8%, 75/75 sizing, exits on NFCI > 0 / T10Y2Y < −0.20 / ratio +3% / 60 sessions, 10-day cooldown. Two engine conventions, not parameter changes: the proposal says "execute at the next open", the engine trades at the next close (role card: don't shift signals); and weekly rebalancing is expressed via `rebalance: weekly` in the spec.

## 6. My view — what I'd worry about with real money
1. **Sample is too small to believe any number.** 10 entries in 15 years means even a "good" Sharpe here is noise; this cannot be monetized as a systematic book.
2. **The trigger buys the top of an extended growth move.** Requiring IWO to be 8% ahead of IWN over 60 days before entering value is momentum-chasing the wrong leg; 2020 shows the loose-regime melt-up keeps running after the gate fires and the short IWO leg gets squeezed.
3. **The thesis is regime-conditional and the gate is self-defeating:** NFCI < −0.20 and T10Y2Y > 0 rarely co-exist with an 8% growth extension, so the strategy mostly sits in cash and collects nothing.
4. **Short-side costs and squeeze risk:** shorting IWO (unprofitable small-cap growth) in loose conditions carries borrow and squeeze risk on exactly the days the pair loses most.
5. **No edge even before costs:** the base is flat-to-negative net and at 2× costs; there is nothing here for the PM to size into.
