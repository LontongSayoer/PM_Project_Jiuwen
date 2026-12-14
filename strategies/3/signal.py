"""Signal for strategy 3: Long TLT: buy duration on year-end funding stress plus disinflation flight to quality"""

import numpy as np
import pandas as pd


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close.

    Long TLT (weight = params['weight'] of NAV) when, all at once:
      (a) DFF one-day change >= entry_dff  (funding stress spike)
      (b) VIX >= vix_entry                 (risk-off)
      (c) T10YIE <= be_entry               (disinflation intact)
    Exit at the next close (engine timing) when any of:
      DFF one-day change < exit_dff (stress normalised),
      VIX < vix_exit,
      T10YIE > be_exit,
      max_hold trading days since entry elapsed,
      TLT closes <= stop below the entry close (hard stop).
    No re-entry within cooldown trading days after an exit.
    The engine trades at the next close and charges all costs.
    """
    idx = data.close.index
    n = len(idx)

    tlt = data.close["TLT"].reindex(idx).ffill().to_numpy()
    dff = data.macro["DFF"].reindex(idx).ffill().to_numpy()
    vix = data.macro["VIX"].reindex(idx).ffill().to_numpy()
    be = data.macro["T10YIE"].reindex(idx).ffill().to_numpy()

    dff_chg = np.full(n, np.nan)
    dff_chg[1:] = dff[1:] - dff[:-1]

    weight = float(params.get("weight", 0.20))
    entry_dff = float(params.get("entry_dff", 0.10))
    vix_entry = float(params.get("vix_entry", 20.0))
    be_entry = float(params.get("be_entry", 2.20))
    exit_dff = float(params.get("exit_dff", 0.0))
    vix_exit = float(params.get("vix_exit", 16.0))
    be_exit = float(params.get("be_exit", 2.40))
    max_hold = int(params.get("max_hold", 30))
    stop = float(params.get("stop", 0.05))
    cooldown = int(params.get("cooldown", 10))

    w = np.zeros(n)
    in_pos = False
    entry_price = np.nan
    entry_i = -1
    cooldown_until = -1

    for i in range(n):
        dc = dff_chg[i]
        vi = vix[i]
        bi = be[i]

        if in_pos:
            exit_now = False
            if not np.isnan(dc) and dc < exit_dff:
                exit_now = True
            elif not np.isnan(vi) and vi < vix_exit:
                exit_now = True
            elif not np.isnan(bi) and bi > be_exit:
                exit_now = True
            elif (i - entry_i) >= max_hold:
                exit_now = True
            elif not np.isnan(tlt[i]) and not np.isnan(entry_price) and tlt[i] <= entry_price * (1.0 - stop):
                exit_now = True
            if exit_now:
                in_pos = False
                cooldown_until = i + cooldown

        if not in_pos and i >= cooldown_until:
            ok = (
                not np.isnan(dc) and dc >= entry_dff
                and not np.isnan(vi) and vi >= vix_entry
                and not np.isnan(bi) and bi <= be_entry
            )
            if ok:
                in_pos = True
                entry_i = i
                entry_price = tlt[i]

        if in_pos:
            w[i] = weight

    return pd.DataFrame({"TLT": w}, index=idx)
