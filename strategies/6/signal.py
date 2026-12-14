"""Signal for strategy 6: Late-cycle credit quality spread: short high-yield vs long investment-grade when HY OAS widens faster than IG

SUBSTITUTION (documented in the QR report): the proposal conditions on FRED OAS series
BAMLH0A0HYM2 (HY OAS) and BAMLC0A0CM (IG OAS), but this environment only stores those
series from 2023-12-13, i.e. almost entirely inside the holdout, so the OAS-based idea
cannot trade in-sample. The OAS conditions are therefore proxied with price-based spreads:
  - "HY OAS widens >= 15bp in 5 sessions"  -> HYG 5-session return minus LQD 5-session
    return <= -widen_thresh (HY underperforming IG), calibrated so 15bp of HY OAS widen
    maps to roughly -0.25% of HY-vs-IG relative return.
  - "quality spread HY-IG OAS >= 2.5"      -> 60-session cumulative HYG-minus-LQD return
    <= -qs_entry_thresh, calibrated so a ~2.5% OAS quality spread maps to about -1.5%.
  - "DGS2 >= 4.0" uses the real series (full history available) unchanged.
The instruments (HYG short / LQD long), the DGS2 filter, stops and cooldown follow the
proposal as written.
"""

import numpy as np
import pandas as pd
import math


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close.

    Entry (all conditions on the close of the decision date):
      (a) HYG 5-session return - LQD 5-session return <= -widen_thresh
          (proxy: HY OAS widened at least ~15bp in 5 sessions vs contained IG)
      (b) HYG 60-session cumulative return - LQD 60-session cumulative return
          <= -qs_entry_thresh (proxy: HY-IG quality spread elevated, ~2.5+)
      (c) US 2-year yield (DGS2) >= dgs2_entry (4.0, restrictive front end)
    Position: short HYG = leg_size of NAV, long LQD = leg_size of NAV.
    Exit at the next close when any of:
      - HYG 5s ret - LQD 5s ret >= +widen_exit_thresh (widening reversing)
      - HYG 60s cum - LQD 60s cum >= -qs_exit_thresh (quality spread compressed)
      - max_hold sessions since entry
      - HYG 5-session return > hyg_stop (+2%, sharp tightening / short squeeze)
      - LQD 5-session return < lqd_stop (-3%, IG leg breaking down)
    One position at a time; no re-entry within cooldown sessions of an exit.
    The engine trades at the NEXT close and charges all costs; signals are not shifted here.
    """
    widen_thresh = float(params.get("widen_thresh", 0.0025))
    widen_exit_thresh = float(params.get("widen_exit_thresh", 0.0025))
    qs_entry_thresh = float(params.get("qs_entry_thresh", 0.015))
    qs_exit_thresh = float(params.get("qs_exit_thresh", 0.005))
    dgs2_entry = float(params.get("dgs2_entry", 4.0))
    max_hold = int(params.get("max_hold", 25))
    cooldown = int(params.get("cooldown", 10))
    leg_size = float(params.get("leg_size", 0.10))
    hyg_stop = float(params.get("hyg_stop", 0.02))
    lqd_stop = float(params.get("lqd_stop", -0.03))

    close = data.close
    hy = close["HYG"]
    lq = close["LQD"]
    idx = close.index

    dgs2 = data.macro["DGS2"].reindex(idx).ffill()

    # Price-based spread proxies (all from past data only).
    rel5 = hy.pct_change(5) - lq.pct_change(5)
    cum60 = hy.pct_change(60) - lq.pct_change(60)
    hyg5 = hy.pct_change(5)
    lqd5 = lq.pct_change(5)

    def valid(x):
        try:
            return bool(x == x)
        except Exception:
            return False

    w_hyg = pd.Series(0.0, index=idx, dtype=float)
    w_lqd = pd.Series(0.0, index=idx, dtype=float)

    in_pos = False
    entry_i = None
    exit_i = None

    for i in range(len(idx)):
        d = idx[i]
        r5 = rel5.loc[d]
        c60 = cum60.loc[d]
        r2 = dgs2.loc[d]
        if not in_pos:
            cooldown_ok = (exit_i is None) or (i - exit_i) >= cooldown
            widen_ok = valid(r5) and r5 <= -widen_thresh
            qs_ok = valid(c60) and c60 <= -qs_entry_thresh
            rate_ok = valid(r2) and r2 >= dgs2_entry
            traded_ok = valid(hy.loc[d]) and valid(lq.loc[d])
            if cooldown_ok and widen_ok and qs_ok and rate_ok and traded_ok:
                w_hyg.loc[d] = -leg_size
                w_lqd.loc[d] = leg_size
                in_pos = True
                entry_i = i
        else:
            days_held = i - entry_i
            h5 = hyg5.loc[d]
            l5 = lqd5.loc[d]
            exit_cond = (
                (valid(r5) and r5 >= widen_exit_thresh)
                or (valid(c60) and c60 >= -qs_exit_thresh)
                or days_held >= max_hold
                or (valid(h5) and h5 > hyg_stop)
                or (valid(l5) and l5 < lqd_stop)
            )
            if exit_cond:
                w_hyg.loc[d] = 0.0
                w_lqd.loc[d] = 0.0
                in_pos = False
                exit_i = i
            else:
                w_hyg.loc[d] = -leg_size
                w_lqd.loc[d] = leg_size

    out = pd.DataFrame({"HYG": w_hyg, "LQD": w_lqd}, index=idx)
    return out
