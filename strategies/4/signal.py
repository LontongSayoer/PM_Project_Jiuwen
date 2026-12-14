"""Signal for strategy 4: Cross-asset time-series momentum: ride 12-month trends across equities, bonds, gold, commodities, dollar and credit.

As proposed (strategy 4, analyst-systematic):
- Monthly evaluation on the first scheduled trading day of each month (data.schedule).
- Momentum M_i = close[t-skip] / close[t-mom_lookback] - 1: trailing 12-month return
  skipping the most recent month (skip=21, mom_lookback=252).
- Direction d_i = +1 if M_i > 0 else -1.
- Raw weight w_i = d_i * min(vol_target / sigma_i, max_weight), where sigma_i is the
  annualized standard deviation of daily returns over the last vol_window (60) sessions.
- Weights scaled down proportionally if gross exceeds gross_cap (1.5); below the cap the
  gross stays at its raw level. The engine also enforces the 1.5 mandate cap.
- Per-leg hard stop: any open leg down more than stop (12%) from its entry price is
  closed at that close and reopens at the next monthly decision if its signal is still on.
- Entry price is the next close after the decision date, i.e. the engine's execution
  close (the proposal's 'next day's open' is not available in this engine, so execution
  follows the engine convention of the next close; signals are not shifted here and
  costs are not modelled here).
"""

import math

import numpy as np
import pandas as pd


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close."""
    mom_lookback = int(params.get("mom_lookback", 252))
    skip = int(params.get("skip", 21))
    vol_window = int(params.get("vol_window", 60))
    vol_target = float(params.get("vol_target", 0.10))
    max_weight = float(params.get("max_weight", 0.35))
    gross_cap = float(params.get("gross_cap", 1.5))
    stop = float(params.get("stop", 0.12))

    close = data.close
    idx = close.index
    cols = list(close.columns)
    n = len(idx)
    ann = math.sqrt(252.0)

    # Past-only momentum and realised volatility (no negative shifts).
    mom = close.shift(skip) / close.shift(mom_lookback) - 1.0
    sigma = close.pct_change().rolling(vol_window).std() * ann

    # First scheduled session of each month, restricted to sessions that have data.
    sched = pd.DatetimeIndex(data.schedule)
    df = pd.DataFrame({"d": sched, "k": sched.to_period("M")})
    firsts = df.groupby("k")["d"].min()
    decisions = pd.DatetimeIndex(firsts.to_numpy())
    decisions = decisions[decisions.isin(idx)]
    dec_set = set(decisions)

    w = pd.DataFrame(np.nan, index=idx, columns=cols, dtype=float)
    weights_now = pd.Series(0.0, index=cols, dtype=float)
    entry = pd.Series(np.nan, index=cols, dtype=float)
    open_leg = pd.Series(False, index=cols, dtype=bool)

    for i in range(n):
        d = idx[i]
        if d in dec_set:
            # Monthly decision: momentum direction, vol-scaled size, gross cap.
            neww = pd.Series(0.0, index=cols, dtype=float)
            for t in cols:
                m = mom.loc[d, t]
                s = sigma.loc[d, t]
                if m == m and s == s and s > 0:
                    direction = 1.0 if m > 0 else -1.0
                    neww[t] = direction * min(vol_target / s, max_weight)
            gross = neww.abs().sum()
            if gross > gross_cap and gross > 0:
                neww = neww * (gross_cap / gross)
            weights_now = neww
            # Entry price = the next close (engine execution price).
            nxt = idx[i + 1] if i + 1 < n else None
            for t in cols:
                if weights_now[t] != 0 and nxt is not None:
                    p0 = close.loc[nxt, t]
                    entry[t] = p0
                    open_leg[t] = bool(p0 == p0) and p0 > 0
                else:
                    entry[t] = np.nan
                    open_leg[t] = False
            w.loc[d] = weights_now.values
        else:
            # Dense target table: carried weights are emitted on every session so the
            # engine's change detection holds the book between monthly decisions.
            # Per-leg hard stop: close any leg down more than `stop` from its entry.
            changed = False
            for t in cols:
                if open_leg[t]:
                    p = close.loc[d, t]
                    if p == p and entry[t] == entry[t] and entry[t] > 0:
                        loss = np.sign(weights_now[t]) * (p / entry[t] - 1.0)
                        if loss < -stop:
                            weights_now[t] = 0.0
                            entry[t] = np.nan
                            open_leg[t] = False
                            changed = True
            w.loc[d] = weights_now.values

    return w
