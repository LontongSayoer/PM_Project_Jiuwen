"""Signal for strategy 14: Long SLV vs short GLD while the gold/silver ratio at ~86 compresses toward UBS's 75-80 fair band in a risk-on melt-up

Implemented exactly as proposed: daily closes; R = GLD/SLV close ratio.
Entry (all conditions on the same close):
  (1) VIX < vix_entry (22)
  (2) SPX close above its spx_lookback (200)-day SMA
  (3) R > MA_lookback(R) + z_thresh * SD_lookback(R)   (z_thresh = 1.0)
Position: long SLV = +leg_size (15%) of NAV, short GLD = -leg_size (15%) of NAV
  (equal notional legs, gross sleeve 30%); rebalance weekly to restore equal notional.
Exit (decided at a close, engine trades next close) on the first of:
  (1) VIX >= vix_exit (25)
  (2) R < MA_lookback(R)
  (3) SPX close < its spx_lookback-day SMA
  (4) max_hold (40) trading days elapsed
  (5) Hard stop: R > hard_stop (1.10) * entry R
No re-entry within cooldown (10) trading days of an exit.
The engine trades at the NEXT close and charges all costs; signals are not shifted here.
"""

import numpy as np
import pandas as pd
import math


def signal(data, params):
    lookback = int(params.get("lookback", 200))
    z_thresh = float(params.get("z_thresh", 1.0))
    vix_entry = float(params.get("vix_entry", 22.0))
    vix_exit = float(params.get("vix_exit", 25.0))
    spx_lookback = int(params.get("spx_lookback", 200))
    max_hold = int(params.get("max_hold", 40))
    hard_stop = float(params.get("hard_stop", 1.10))
    cooldown = int(params.get("cooldown", 10))
    leg_size = float(params.get("leg_size", 0.15))

    close = data.close
    idx = close.index
    gld = close["GLD"]
    slv = close["SLV"]

    # R = GLD/SLV close ratio; rolling mean and std of the ratio (past data only).
    r = gld / slv
    r_ma = r.rolling(lookback, min_periods=lookback).mean()
    r_sd = r.rolling(lookback, min_periods=lookback).std()

    # Published macro: VIX and SPX, already delayed to their release dates.
    spx = data.macro["SPX"].reindex(idx).ffill()
    vix = data.macro["VIX"].reindex(idx).ffill()
    spx_ma = spx.rolling(spx_lookback, min_periods=spx_lookback).mean()

    def valid(x):
        try:
            return bool(x == x) and not pd.isna(x)
        except Exception:
            return False

    w_gld = pd.Series(0.0, index=idx, dtype=float)
    w_slv = pd.Series(0.0, index=idx, dtype=float)

    in_pos = False
    entry_i = None
    entry_r = None
    exit_i = None

    for i in range(len(idx)):
        d = idx[i]
        ratio = r.loc[d]
        if not in_pos:
            cooldown_ok = (exit_i is None) or (i - exit_i) >= cooldown
            vix_ok = valid(vix.loc[d]) and vix.loc[d] < vix_entry
            spx_ok = valid(spx.loc[d]) and valid(spx_ma.loc[d]) and spx.loc[d] > spx_ma.loc[d]
            ratio_ok = (valid(r_ma.loc[d]) and valid(r_sd.loc[d])
                        and ratio > r_ma.loc[d] + z_thresh * r_sd.loc[d])
            traded_ok = valid(gld.loc[d]) and valid(slv.loc[d])
            if cooldown_ok and vix_ok and spx_ok and ratio_ok and traded_ok:
                w_gld.loc[d] = -leg_size
                w_slv.loc[d] = leg_size
                in_pos = True
                entry_i = i
                entry_r = ratio
        else:
            days_held = i - entry_i
            exit_cond = (
                (valid(vix.loc[d]) and vix.loc[d] >= vix_exit)
                or (valid(r_ma.loc[d]) and ratio < r_ma.loc[d])
                or (valid(spx.loc[d]) and valid(spx_ma.loc[d]) and spx.loc[d] < spx_ma.loc[d])
                or days_held >= max_hold
                or (valid(entry_r) and ratio > hard_stop * entry_r)
            )
            if exit_cond:
                w_gld.loc[d] = 0.0
                w_slv.loc[d] = 0.0
                in_pos = False
                exit_i = i
                entry_r = None
            else:
                w_gld.loc[d] = -leg_size
                w_slv.loc[d] = leg_size

    return pd.DataFrame({"GLD": w_gld, "SLV": w_slv}, index=idx)
