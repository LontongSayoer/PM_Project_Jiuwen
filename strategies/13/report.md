# QR report — Strategy 13: Defensive rotation (long XLP+XLV vs short XLY) on HY credit widening into a melt-up

## 1. Verdict
**FAIL** (from `./desk qr stop 13`, stopped early on the in-sample run; holdout never opened).
Why: the long-defensive/short-XLY sleeve has a negative excess Sharpe (−0.13 vs T-bills) over 15 in-sample years, all six nearby parameter sets are also negative, and the trade is in only ~12% of days — it earns a little in the first weeks of credit stress but bleeds in melt-up continuation and is flat through capitulation, so after costs it loses to cash.

## 2. Key numbers (in-sample 2007-01-03 → 2021-12-14, 14.94y)
- Holdout Sharpe: **not run** (stopped early; holdout 2021-12-15+ stayed unopened).
- In-sample Sharpe (excess of T-bills, net of costs): **−0.134**; stressed-cost Sharpe (2× costs): **−0.189**.
- Annual return: **+0.74%** (≈0.80%/yr is T-bill on idle cash; the sleeve itself adds ≈ nothing); annual vol 0.45%; worst drawdown **−1.09%**.
- Cost drag: **~0.024%/yr** (turnover 0.56/yr on a 20% gross sleeve) — costs are small, not the problem.
- Trials: **7** (1 base + 6 neighbours); neighbour Sharpes −0.118 / −0.116 / −0.033 / −0.134 / −0.134 / −0.134 — all negative. 63 entries in-sample; in position 12.2% of days.

## 3. Gates
Stopped before the holdout gates ran; the in-sample facts already fail the bar:
- **Holdout Sharpe (fail)**: needs ≥0.5; in-sample is −0.13, so the holdout had no realistic chance and was not opened.
- **Nearby parameters (fail)**: 0 of 6 neighbours profitable — the weakness is not a parameter accident.
- **Profitable at 2× costs (fail)**: −0.19.
- **Enough trades (pass)**: 63 entries. **Look-ahead (pass)**: none found. **Max drawdown (pass)**: 1.1%, but only because the sleeve is flat most of the time.
- **Macro history (warn)**: BAMLH0A0HYM2 only exists from Dec-2023 in this environment → the OAS trigger was approximated (see §5). This warn would have applied to the holdout run too.

## 4. What drives it
By-year gross attribution is a tug-of-war. Winners: 2007 +0.5%, 2015 +0.6%, 2020 +0.4%, 2016 +0.1% — the first weeks of credit widening while VIX is still <30 (the short XLY / long DEF spread pays early). Losers: 2008 −1.3%, 2009 −0.5%, 2019 −0.5%, 2022 −0.3% — the "melt-up continuation" the proposal itself flagged as the top risk: XLY keeps grinding higher while credit widens slowly, and the 120-day stop is not enough (2019 held to max-hold while bleeding). The VIX≥35 exit then closes the position exactly when the defensive trade would have paid (2020 exit in late Feb, March crash unhedged). Benchmark SPY: ~+10%/yr over the same window — this sleeve never competes; its total return is dominated by cash interest, and the spread trade loses to T-bills after costs.

## 5. How the idea was changed to make it testable
Traded instruments unchanged (XLP/XLV/XLY, 5%/5%/−10%, weekly 50/50 & 1:1, 10-day no-re-entry, 120-day stop). One documented macro substitution: **BAMLH0A0HYM2 has no pre-2023 history here**, so the OAS gates used an HYG-vs-LQD relative-return proxy chosen before any run — credit "wide" = 60-day HYG−LQD cumulative return < −2%, "widening ≥ +15bp" = 21-day < −0.5%, "tightening ≤ −10bp" = 21-day > +0.3%; HYG/LQD sit in the spec as zero-weight proxy inputs (the signal can only see spec instruments). The proposal's sleeve vol cap (2.5% ann.) was tested as a neighbour rather than in the base, per its phrasing as a cap on the fixed 10% notional. Engine fills at next close (its own timing rule) instead of "Tuesday open". One earlier run failed with "never takes a position" (units bug in proxy thresholds) and logged no trial.

## 6. My view for real money
I would not trade this with real money. The sleeve is flat ~88% of the time — a 0.45% vol "strategy" that mostly earns the cash rate, so even a good version contributes ~0.5–1%/yr of return at 10% per leg, before borrow on the XLY short. Structurally, the VIX≥35 exit guarantees you are out when the defensive bid is strongest, and the XLY short is a melt-up liability (2019, 2022) the 120-day stop cannot contain; the proposal's own risk note concedes XLP is a crowded low-vol trade that can be wrong for reasons that have nothing to do with the consumer. Finally, the whole credit premise was untestable pre-2023 — the HYG/LQD proxy shifts entry timing and is not the desk's BAMLH0A0HYM2 3.5/+15bp gate, so any later "it works with real OAS" claim would be new evidence, not a revival of this test.
