"""Signal for strategy 2: US low-vol vs high-beta style spread, entered when VIX > 20 and SPX below its 200-day"""

import numpy as np
import pandas as pd


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close.

    Long SPLV / short SPHB while VIX > vix_entry and SPX < its sma_window-day SMA.
    Exit when VIX < vix_exit for vix_exit_days consecutive sessions, or SPX closes back
    above its SMA; hard exit when the SPLV/SPHB ratio closes below its ratio_stop-day low.
    No re-entry for reentry_ban sessions after an exit. Sizing targets each leg at
    vol_target annualized vol from vol_window-day trailing returns; rebalance every Friday.
    The engine trades at the NEXT close, charges all costs and caps gross at the mandate.
    """
    close = data.close
    macro = data.macro
    idx = close.index

    vix_entry = float(params["vix_entry"])
    vix_exit = float(params["vix_exit"])
    vix_exit_days = int(params["vix_exit_days"])
    sma_window = int(params["sma_window"])
    ratio_stop = int(params["ratio_stop"])
    reentry_ban = int(params["reentry_ban"])
    vol_target = float(params["vol_target"])
    vol_window = int(params["vol_window"])

    vix = macro["VIX"].reindex(idx).ffill()
    spx = macro["SPX"].reindex(idx).ffill()
    sma = spx.rolling(sma_window, min_periods=sma_window).mean()

    # Entry regime: VIX above threshold and SPX below its SMA (both known at the close).
    enter = (vix > vix_entry) & (spx < sma)

    # Soft exits: VIX below threshold for vix_exit_days consecutive sessions, or SPX above its SMA.
    vix_low_run = (vix < vix_exit).astype(float).rolling(vix_exit_days, min_periods=vix_exit_days).sum()
    exit_soft = (vix_low_run >= vix_exit_days) | (spx > sma)

    # Hard exit: the SPLV/SPHB ratio closes below its ratio_stop-day low (prior sessions only).
    ratio = close["SPLV"] / close["SPHB"]
    ratio_low = ratio.rolling(ratio_stop, min_periods=ratio_stop).min().shift(1)
    exit_hard = ratio < ratio_low

    # Vol-target sizing per leg: vol_target annualized vol from vol_window-day trailing returns.
    ret = close.pct_change()
    vol = ret.rolling(vol_window, min_periods=vol_window).std() * np.sqrt(252.0)
    w_long = (vol_target / vol["SPLV"]).clip(upper=1.5)
    w_short = (-vol_target / vol["SPHB"]).clip(lower=-1.5)

    friday = idx.dayofweek == 4

    rows = {}
    in_pos = False
    ban_until = None
    for i, t in enumerate(idx):
        if in_pos:
            if bool(exit_soft.iloc[i]) or bool(exit_hard.iloc[i]):
                rows[t] = {"SPLV": 0.0, "SPHB": 0.0}
                in_pos = False
                ban_until = i + reentry_ban
            elif friday[i]:
                rows[t] = {"SPLV": w_long.iloc[i], "SPHB": w_short.iloc[i]}
        else:
            can_enter = (ban_until is None) or (i >= ban_until)
            if can_enter and bool(enter.iloc[i]) and not np.isnan(w_long.iloc[i]) and not np.isnan(w_short.iloc[i]):
                rows[t] = {"SPLV": w_long.iloc[i], "SPHB": w_short.iloc[i]}
                in_pos = True

    return pd.DataFrame.from_dict(rows, orient="index").reindex(columns=["SPLV", "SPHB"])
