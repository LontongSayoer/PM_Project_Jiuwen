"""Signal for strategy 15: Small-cap value catch-up: long IWN vs short IWO while the 2s10s holds positive and financial conditions stay loose.

As proposed (strategy 15, analyst-equity):
- Evaluation daily on the close. Macro gates use published values already delayed to their
  release date in data.macro: NFCI (weekly, 7-day lag) and T10Y2Y (daily, 1-day lag).
- ENTRY on a close when all three hold on the same date:
    1) NFCI < nfci_entry (-0.20);
    2) T10Y2Y > curve_entry (0.00);
    3) IWO trailing ext_lookback-day return minus IWN trailing ext_lookback-day return
       > ext_threshold (+8.0%) - small-cap growth is extended vs value.
- Sizing: long IWN long_weight (75% of NAV), short IWO short_weight (-75% of NAV),
  dollar-neutral, gross 150%. The spec uses weekly rebalancing back to these targets.
- EXIT on a close when NFCI > nfci_exit (0.00), or T10Y2Y < curve_exit (-0.20), or the
  IWN/IWO close ratio has risen more than ratio_exit_pct (3%) above the entry ratio
  (catch-up complete), or max_hold (60) trading days have elapsed.
- No re-entry within cooldown (10) trading days of an exit.

The engine trades at the NEXT close and charges all costs; signals are not shifted here.
"""

import pandas as pd


def signal(data, params):
    """Return target weights (dates x tickers) decided at each day's close."""
    nfci_entry = float(params.get("nfci_entry", -0.20))
    nfci_exit = float(params.get("nfci_exit", 0.00))
    curve_entry = float(params.get("curve_entry", 0.00))
    curve_exit = float(params.get("curve_exit", -0.20))
    ext_lookback = int(params.get("ext_lookback", 60))
    ext_threshold = float(params.get("ext_threshold", 0.08))
    ratio_exit_pct = float(params.get("ratio_exit_pct", 0.03))
    max_hold = int(params.get("max_hold", 60))
    cooldown = int(params.get("cooldown", 10))
    long_weight = float(params.get("long_weight", 0.75))
    short_weight = float(params.get("short_weight", -0.75))

    close = data.close
    iwn = close["IWN"]
    iwo = close["IWO"]
    nfci = data.macro["NFCI"].reindex(close.index)
    curve = data.macro["T10Y2Y"].reindex(close.index)

    # Trailing returns and the value/growth spread, past-only (no negative shifts).
    iwn_ret = iwn / iwn.shift(ext_lookback) - 1.0
    iwo_ret = iwo / iwo.shift(ext_lookback) - 1.0
    ext = iwo_ret - iwn_ret  # growth minus value: positive means growth extended
    ratio = iwn / iwo       # IWN/IWO close ratio

    idx = close.index
    n = len(idx)
    out = pd.DataFrame(float("nan"), index=idx, columns=["IWN", "IWO"], dtype=float)

    in_pos = False
    entry_i = None
    exit_i = None
    entry_ratio = float("nan")

    for i in range(n):
        d = idx[i]
        if not in_pos:
            cooldown_ok = (exit_i is None) or (i - exit_i) >= cooldown
            if cooldown_ok:
                nf = nfci.loc[d]
                cu = curve.loc[d]
                ex = ext.loc[d]
                r = ratio.loc[d]
                have = bool(nf == nf) and bool(cu == cu) and bool(ex == ex) and bool(r == r)
                if have and nf < nfci_entry and cu > curve_entry and ex > ext_threshold:
                    out.loc[d, "IWN"] = long_weight
                    out.loc[d, "IWO"] = short_weight
                    in_pos = True
                    entry_i = i
                    entry_ratio = r
        else:
            days_held = i - entry_i
            nf = nfci.loc[d]
            cu = curve.loc[d]
            r = ratio.loc[d]
            ratio_ok = bool(r == r) and r > entry_ratio * (1.0 + ratio_exit_pct)
            exit_now = (days_held >= max_hold
                        or (nf == nf and nf > nfci_exit)
                        or (cu == cu and cu < curve_exit)
                        or ratio_ok)
            if exit_now:
                out.loc[d, "IWN"] = 0.0
                out.loc[d, "IWO"] = 0.0
                in_pos = False
                exit_i = i

    return out
