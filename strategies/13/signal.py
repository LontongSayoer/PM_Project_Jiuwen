"""Signal for strategy 13: Defensive rotation: long staples/healthcare vs short discretionary while consumer credit stress builds

Tested AS PROPOSED, with one documented data substitution: the desk's HY OAS trigger
(BAMLH0A0HYM2) only has history from Dec-2023 in this environment, so it is approximated
by HYG vs LQD relative returns (HYG underperforming LQD = HY credit widening). HYG and LQD
are listed as instruments ONLY as proxy inputs; the signal always gives them zero weight,
so the engine never trades them.

Every Monday, on the close: enter long DEF = 50/50 XLP+XLV vs short XLY (dollar-neutral)
when ALL of (1) credit is wide AND widening - the proxy for 'OAS level > 3.5 and 21d change
>= +15bp' is a 60-session HYG-LQD cumulative log return below cr_level_entry and a
21-session HYG-LQD cumulative log return below cr_chg21_entry (HYG lagging LQD); (2) the
DEF/XLY ratio's 20-day % change > -1% (the defensive bid is not collapsing); (3) VIX < 30.
Exit on a Monday close when the 21-session HYG-LQD return rises above cr_chg21_exit
(proxy for 'OAS 21d change <= -10bp'), or VIX >= 35, or DEF/XLY closes more than 5% below
its 20-day average, or 120 trading days in position. No re-entry for 10 trading days after
an exit. Sizing: each leg 10% of NAV (long 5% XLP + 5% XLV, short 10% XLY), rebalanced
every Monday to 50/50 DEF and 1:1 notional. The engine trades the target at the NEXT close
and charges all costs, so nothing is shifted here.

The proposal's sleeve vol cap (25% of the 10% portfolio target vol = 2.5% ann. sleeve vol)
is off in the base run (fixed 10% notional per leg) and tested as a neighbour with a 60-day
trailing annualised sleeve-vol scaler.
"""

import numpy as np
import pandas as pd


def signal(data, params):
    """Return target weights (dates x tickers) decided at each Monday's close.

    data.close / .open / .high / .low / .volume: DataFrames, one column per instrument
    data.macro: published macro values by date; data.events: news with a `session` date
    Weights are fractions of capital. The engine trades them at the NEXT close and charges all costs.
    """
    close = data.close
    macro = data.macro
    idx = close.index

    # ---- parameters, chosen from the proposal's reasoning before seeing any result ----
    cr_level_entry = float(params["cr_level_entry"])      # % 60d HYG-LQD; below = credit wide
    cr_chg21_entry = float(params["cr_chg21_entry"])      # % 21d HYG-LQD; below = widening impulse
    cr_chg21_exit = float(params["cr_chg21_exit"])        # % 21d HYG-LQD; above = tightening exit
    ratio_chg20_floor = float(params["ratio_chg20_floor"])  # e.g. -0.01 = -1%
    vix_entry_max = float(params["vix_entry_max"])
    vix_exit_min = float(params["vix_exit_min"])
    ratio_stop = float(params["ratio_stop"])              # e.g. 0.05 = 5% below the 20-day mean
    max_hold = int(params["max_hold"])                    # trading days in position
    reentry_ban = int(params["reentry_ban"])              # trading days with no re-entry
    sleeve_vol_cap = float(params.get("sleeve_vol_cap", 0.0))
    vol_window = int(params.get("vol_window", 20))

    # ---- inputs ----
    vix = macro["VIX"].reindex(idx).ffill()

    # HY OAS proxy: HYG underperforming LQD tracks HY credit widening. In log units, the
    # 21d/60d cumulative HYG-LQD return is the change in the HY-vs-IG spread.
    hyg = np.log(close["HYG"])
    lqd = np.log(close["LQD"])
    rel = hyg - lqd
    cr_chg21 = rel - rel.shift(21)          # 21-session HYG-LQD cumulative return (in %)
    cr_chg60 = rel - rel.shift(60)          # 60-session HYG-LQD cumulative return (level proxy)

    # DEF relative ratio: 50/50 XLP+XLV vs XLY (the defensive bid vs the crowded beta).
    def_ratio = (0.5 * close["XLP"] + 0.5 * close["XLV"]) / close["XLY"]
    ratio_chg20 = def_ratio / def_ratio.shift(20) - 1.0
    ratio_mean20 = def_ratio.rolling(20, min_periods=20).mean()

    # ---- gates, evaluated at the close of each Monday ----
    entry_all = (
        (cr_chg60 < cr_level_entry)          # credit is wide (proxy for OAS level > 3.5)
        & (cr_chg21 < cr_chg21_entry)        # credit is widening (proxy for 21d change >= +15bp)
        & (ratio_chg20 > ratio_chg20_floor)  # the defensive bid is not collapsing
        & (vix < vix_entry_max)
    )
    exit_any = (
        (cr_chg21 > cr_chg21_exit)           # credit tightening (proxy for 21d change <= -10bp)
        | (vix >= vix_exit_min)
        | (def_ratio < (1.0 - ratio_stop) * ratio_mean20)
    )

    # ---- sizing: each leg 10% of NAV; 50/50 DEF split and 1:1 long/short notional ----
    w_long = pd.Series(0.05, index=idx)   # 5% XLP + 5% XLV = 10% long DEF leg
    w_short = pd.Series(-0.10, index=idx)  # 10% short XLY leg

    if sleeve_vol_cap > 0.0:
        # Optional overlay: scale the whole sleeve so its trailing annualised vol stays
        # within the cap (25% of the 10% target portfolio vol = 2.5%). Off in the base run.
        ret = close.pct_change()
        sleeve_ret = 0.05 * ret["XLP"] + 0.05 * ret["XLV"] - 0.10 * ret["XLY"]
        sleeve_vol = sleeve_ret.rolling(vol_window, min_periods=vol_window).std() * np.sqrt(252.0)
        scale = (sleeve_vol_cap / sleeve_vol).clip(upper=1.0)
        w_long = (w_long * scale).fillna(0.0)
        w_short = (w_short * scale).fillna(0.0)

    monday = idx.dayofweek == 0
    rows = {}
    in_pos = False
    entry_day = None
    ban_until = None
    for i, t in enumerate(idx):
        if not monday[i]:
            continue
        if in_pos:
            days_in = i - entry_day
            if bool(exit_any.iloc[i]) or days_in >= max_hold:
                rows[t] = {"XLP": 0.0, "XLV": 0.0, "XLY": 0.0}
                in_pos = False
                ban_until = i + reentry_ban
            else:
                rows[t] = {"XLP": float(w_long.iloc[i]), "XLV": float(w_long.iloc[i]),
                           "XLY": float(w_short.iloc[i])}
        else:
            can_enter = (ban_until is None) or (i >= ban_until)
            ready = can_enter and not np.isnan(w_long.iloc[i]) and bool(entry_all.iloc[i])
            if ready:
                rows[t] = {"XLP": float(w_long.iloc[i]), "XLV": float(w_long.iloc[i]),
                           "XLY": float(w_short.iloc[i])}
                in_pos = True
                entry_day = i

    return pd.DataFrame.from_dict(rows, orient="index").reindex(columns=["XLP", "XLV", "XLY"])
