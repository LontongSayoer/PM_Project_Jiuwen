"""Signal for strategy 1: Yen carry-unwind overlay: buy the funding currency when VIX spikes"""

import numpy as np
import pandas as pd
import math


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close.

    Entry (close T): long FXY if VIX(T) > vix_entry AND USDJPY=X 5-day return < usdjpy_5d_ret
    (the yen is already falling / strengthening). Position = long yen via the FXY ETF;
    USDJPY=X is the conditioning instrument (shorting it is the same yen exposure).
    Exit: VIX(T) < vix_exit OR USDJPY=X 20-day return > usdjpy_20d_ret OR max_hold
    sessions since entry. One unit at a time; no re-entry within cooldown sessions
    of an exit. Size = min(vol_target / realized 20-day annualised vol of FXY, max_weight).
    The engine trades at the NEXT close and charges all costs; signals are not shifted here.
    """
    vix_entry = float(params.get("vix_entry", 25.0))
    vix_exit = float(params.get("vix_exit", 18.0))
    usdjpy_5d_ret = float(params.get("usdjpy_5d_ret", -0.015))
    usdjpy_20d_ret = float(params.get("usdjpy_20d_ret", 0.02))
    max_hold = int(params.get("max_hold", 20))
    cooldown = int(params.get("cooldown", 10))
    max_weight = float(params.get("max_weight", 0.10))
    vol_target = float(params.get("vol_target", 0.05))

    close = data.close
    fxy = close["FXY"]
    usdjpy = close["USDJPY=X"]
    vix = data.macro["VIX"].reindex(close.index)

    # USDJPY=X is quoted yen per dollar: a negative return means the yen strengthened.
    usdjpy_5d = usdjpy / usdjpy.shift(5) - 1.0
    usdjpy_20d = usdjpy / usdjpy.shift(20) - 1.0

    # Realised 20-day annualised volatility of FXY, from past returns only.
    fxy_ret = fxy.pct_change()
    fxy_vol = fxy_ret.rolling(20).std() * math.sqrt(252.0)

    idx = close.index
    w = pd.Series(0.0, index=idx, dtype=float)

    in_pos = False
    entry_i = None
    exit_i = None

    for i in range(len(idx)):
        d = idx[i]
        v = vix.loc[d]
        vix_ok = bool(v == v)  # not NaN
        if not in_pos:
            cooldown_ok = (exit_i is None) or (i - exit_i) >= cooldown
            entry_ok = (vix_ok and v > vix_entry
                        and usdjpy_5d.loc[d] < usdjpy_5d_ret
                        and fxy.loc[d] == fxy.loc[d])  # FXY actually traded
            if cooldown_ok and entry_ok:
                vol = fxy_vol.loc[d]
                weight = max_weight if (vol != vol) else min(vol_target / vol, max_weight)
                w.loc[d] = weight
                in_pos = True
                entry_i = i
        else:
            days_held = i - entry_i
            exit_cond = (vix_ok and v < vix_exit) or (usdjpy_20d.loc[d] > usdjpy_20d_ret) or days_held >= max_hold
            if exit_cond:
                w.loc[d] = 0.0
                in_pos = False
                exit_i = i
            else:
                vol = fxy_vol.loc[d]
                weight = max_weight if (vol != vol) else min(vol_target / vol, max_weight)
                w.loc[d] = weight

    out = pd.DataFrame({"FXY": w, "USDJPY=X": pd.Series(0.0, index=idx)}, index=idx)
    return out
