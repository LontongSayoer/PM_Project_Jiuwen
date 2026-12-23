# ruff: noqa: E501
"""Independent check of the desk's results for ideas 1 to 6, and of the size of the live paper portfolio.

Does NOT import pmdesk. The desk engine compounds dollar positions by daily returns; this script instead
keeps a share count and a cash account, and re-derives each signal from the written rules. Nothing on or
after HOLDOUT is read, except for idea 4, whose hidden period the desk itself has already opened. Run: .venv/bin/python report/eval/replicate.py
"""
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "cache"
START, HOLDOUT = pd.Timestamp("2007-01-01"), pd.Timestamp("2021-12-13")
TRADE, BORROW, FINANCING = 3e-4, 60e-4, 100e-4   # ETF costs from config/costs.yaml, written out by hand


END = HOLDOUT                                     # first date that may not be read; open_until() moves it


def price(t):
    s = pd.read_parquet(CACHE / "prices" / f"{t}.parquet")["close"]
    return s[s.index < END]


def on_days(s, lag=0, limit=None):
    """Last value published by each session."""
    s = s.copy()
    s.index = s.index + pd.Timedelta(days=lag)
    return s.reindex(s.index.union(DAYS)).ffill(limit=limit).reindex(DAYS)


def fred(code):
    s = pd.read_parquet(CACHE / "fred" / f"{code}.parquet")["value"]
    return on_days(s[s.index < END], lag=1)


def open_until(end):
    """Load the shared series, reading nothing on or after `end`."""
    global END, DAYS, RF, VIX, SPX
    END = end
    spy = price("SPY")
    DAYS = spy[spy.index >= START].index
    RF = fred("DTB3").fillna(0).to_numpy() / 100 / 252
    VIX = on_days(price("_VIX")).to_numpy()
    SPX = on_days(price("_GSPC"))


open_until(HOLDOUT)


FIRST_DAY_INTEREST = True   # the desk credits T-bill interest on day one; a first draft of this script did not


def ledger(closes, targets, weekly=False, cost=1.0):
    """closes/targets: {ticker: array}. Decide at close t, trade at close t+1. Shares + cash accounting."""
    names = list(closes)
    first = RF[0] if FIRST_DAY_INTEREST else 0.0
    cash, shares, equity = 1.0 + first, dict.fromkeys(names, 0.0), [1.0 + first]
    entries, side = 0, dict.fromkeys(names, 0)
    for t in range(1, len(DAYS)):
        prev = {n: shares[n] * closes[n][t - 1] if shares[n] else 0.0 for n in names}
        idle = cash                                     # short proceeds sit in cash and earn T-bills
        cash += idle * RF[t] - max(-idle, 0) * FINANCING * cost / 252
        cash -= sum(max(-v, 0) for v in prev.values()) * BORROW * cost / 252
        value = cash + sum(shares[n] * closes[n][t] for n in names if shares[n])
        old = [targets[n][t - 2] if t > 1 else 0.0 for n in names]
        new = [targets[n][t - 1] for n in names]
        if max(abs(a - b) for a, b in zip(new, old, strict=True)) > 1e-9 or (weekly and DAYS[t].isocalendar()[:2] != DAYS[t - 1].isocalendar()[:2]):
            before = value
            for n, w in zip(names, new, strict=True):
                want = w * before / closes[n][t] if w else 0.0
                traded = abs(want - shares[n]) * closes[n][t] if (want or shares[n]) else 0.0
                cash -= (want - shares[n]) * closes[n][t] if traded else 0.0
                cash -= traded * TRADE * cost
                value -= traded * TRADE * cost
                shares[n] = want
                if np.sign(w) != side[n] and w:
                    entries += 1
                side[n] = np.sign(w)
        equity.append(value)
    e = np.array(equity)
    r = np.concatenate([[first], e[1:] / e[:-1] - 1])
    return {**measure(r, RF), "entries": entries, "daily": r}


def measure(r, rf):
    x, e = r - rf, np.cumprod(1 + r)
    return {"sharpe": round(float(x.mean() / x.std(ddof=1) * math.sqrt(252)), 3), "annual_return": round(float(e[-1] ** (252 / len(e)) - 1), 4),
            "annual_vol": round(float(r.std(ddof=1) * math.sqrt(252)), 4),
            "max_drawdown": round(float(1 - (e / np.maximum.accumulate(np.maximum(e, 1.0))).min()), 4)}


def yen(vix_entry=25, vix_exit=18, r5=-.015, r20=.02, hold=20, cooldown=10):
    fx, usd = on_days(price("FXY"), limit=5), on_days(price("USDJPY_X"), limit=5)
    vol = fx.pct_change(fill_method=None).rolling(20).std().to_numpy() * math.sqrt(252)
    f, u = fx.to_numpy(), usd.to_numpy()
    w, entered, left = np.zeros(len(DAYS)), None, -10**6
    for t in range(len(DAYS)):
        five = u[t] / u[t - 5] - 1 if t >= 5 else np.nan
        twenty = u[t] / u[t - 20] - 1 if t >= 20 else np.nan
        if entered is not None and (VIX[t] < vix_exit or twenty > r20 or t - entered >= hold):
            entered, left = None, t
        elif entered is None and t - left >= cooldown and VIX[t] > vix_entry and five < r5 and f[t] == f[t]:
            entered = t
        if entered is not None:
            w[t] = min(.05 / vol[t], .10) if vol[t] == vol[t] else .10
    return ledger({"FXY": f}, {"FXY": w})


def lowvol(vix_entry=20, vix_exit=16, days=3, sma=200, stop=20, ban=10, window=20):
    lo, hi = on_days(price("SPLV"), limit=5), on_days(price("SPHB"), limit=5)
    size = {n: .10 / (s.pct_change(fill_method=None).rolling(window).std().to_numpy() * math.sqrt(252)) for n, s in (("SPLV", lo), ("SPHB", hi))}
    ratio = (lo / hi).to_numpy()
    floor = (lo / hi).rolling(stop).min().shift(1).to_numpy()
    spx, avg = SPX.to_numpy(), SPX.rolling(sma).mean().to_numpy()
    wl, wh, on, banned, cur = np.zeros(len(DAYS)), np.zeros(len(DAYS)), False, -1, (0.0, 0.0)
    for t in range(len(DAYS)):
        calm = t >= days - 1 and all(VIX[t - k] < vix_exit for k in range(days))
        sized = (min(size["SPLV"][t], 1.5), -min(size["SPHB"][t], 1.5))
        if on and (calm or spx[t] > avg[t] or ratio[t] < floor[t]):
            on, banned, cur = False, t + ban, (0.0, 0.0)
        elif on and DAYS[t].weekday() == 4:
            cur = sized
        elif not on and t >= banned and VIX[t] > vix_entry and spx[t] < avg[t] and sized[0] == sized[0] and sized[1] == sized[1]:
            on, cur = True, sized
        scale = min(1.0, 1.5 / (abs(cur[0]) + abs(cur[1]))) if on else 0.0
        wl[t], wh[t] = cur[0] * scale, cur[1] * scale
    return ledger({"SPLV": lo.to_numpy(), "SPHB": hi.to_numpy()}, {"SPLV": wl, "SPHB": wh})


def duration(dff_up=.10, vix_entry=20, be_entry=2.2, vix_exit=16, be_exit=2.4, hold=30, stop=.05, cooldown=10):
    tlt = on_days(price("TLT"), limit=5).to_numpy()
    step, be = fred("DFF").diff().to_numpy(), fred("T10YIE").to_numpy()
    w, entered, until = np.zeros(len(DAYS)), None, -1
    for t in range(len(DAYS)):
        if entered is not None and (step[t] < 0 or VIX[t] < vix_exit or be[t] > be_exit or t - entered >= hold or tlt[t] <= tlt[entered] * (1 - stop)):
            entered, until = None, t + cooldown
        if entered is None and t >= until and step[t] >= dff_up and VIX[t] >= vix_entry and be[t] <= be_entry:
            entered = t
        w[t] = .20 if entered is not None else 0.0
    return ledger({"TLT": tlt}, {"TLT": w}, weekly=True)


def trend(skip=21, vol_window=60, vol_target=.10, max_weight=.35, mom_lookback=252, stop=.12, cost=1.0, weights_only=False):
    names = ["DBC", "EFA", "GLD", "HYG", "IEF", "SPY", "UUP"]
    px = {n: on_days(price(n), limit=5) for n in names}
    vol = {n: (s.pct_change(fill_method=None).rolling(vol_window).std() * math.sqrt(252)).to_numpy() for n, s in px.items()}
    px = {n: s.to_numpy() for n, s in px.items()}
    w, entry = {n: np.zeros(len(DAYS)) for n in names}, {}
    book = dict.fromkeys(names, 0.0)
    for t in range(len(DAYS)):
        if t and DAYS[t].month != DAYS[t - 1].month:       # first session of a month: new signs and sizes
            for n in names:
                past = px[n][t - skip] / px[n][t - mom_lookback] - 1 if t >= mom_lookback else np.nan
                book[n] = (1 if past > 0 else -1) * min(vol_target / vol[n][t], max_weight) if past == past and vol[n][t] > 0 else 0.0
            total = sum(abs(v) for v in book.values())
            book = {n: v * min(1.0, 1.5 / total) if total else 0.0 for n, v in book.items()}
            entry = {n: px[n][t + 1] for n in names} if t + 1 < len(DAYS) else {}
        else:
            for n in names:
                if book[n] and n in entry and np.sign(book[n]) * (px[n][t] / entry[n] - 1) < -stop:
                    book[n] = 0.0
        for n in names:
            w[n][t] = book[n]
    return {n: float(v[-1]) for n, v in w.items()} if weights_only else ledger(px, w, cost=cost)


# Unscheduled closures. The published calendar still shows them as sessions, so the desk's signal can try to act on one.
CLOSED = ["2012-10-29", "2012-10-30", "2018-12-05"]


def month_turn(exit_session=3, closed=CLOSED):
    w = np.zeros(len(DAYS))
    known = pd.DatetimeIndex(sorted([*DAYS, *map(pd.Timestamp, closed)]))
    months = known.to_period("M")
    act = {}
    for m in months.unique()[:-1]:
        last, after = np.flatnonzero(months == m)[-1], np.flatnonzero(months == m + 1)
        if last >= 1:
            act[known[last - 1]] = 1.0                    # decide one session early, trade at the next close
        if len(after) >= exit_session:
            act[known[after[exit_session - 1] - 1]] = 0.0
    now = 0.0
    for t, d in enumerate(DAYS):
        now = act.get(d, now)
        w[t] = now
    return ledger({"SPY": on_days(price("SPY"), limit=5).to_numpy()}, {"SPY": w})


def credit(widen=.0025, widen_exit=.0025, qs=.015, qs_exit=.005, dgs2=4.0, hold=25, leg=.10, cooldown=10):
    hy, ig = on_days(price("HYG"), limit=5), on_days(price("LQD"), limit=5)
    h5, i5 = hy.pct_change(5, fill_method=None).to_numpy(), ig.pct_change(5, fill_method=None).to_numpy()
    gap60 = (hy.pct_change(60, fill_method=None) - ig.pct_change(60, fill_method=None)).to_numpy()
    two, gap5 = fred("DGS2").to_numpy(), h5 - i5
    w, entered, left = np.zeros(len(DAYS)), None, -10**6
    for t in range(len(DAYS)):
        if entered is not None:
            if gap5[t] >= widen_exit or gap60[t] >= -qs_exit or t - entered >= hold or h5[t] > .02 or i5[t] < -.03:
                entered, left = None, t
        elif t - left >= cooldown and gap5[t] <= -widen and gap60[t] <= -qs and two[t] >= dgs2:
            entered = t
        w[t] = leg if entered is not None else 0.0
    return ledger({"HYG": hy.to_numpy(), "LQD": ig.to_numpy()}, {"HYG": -w, "LQD": w})


def hold(t):
    return ledger({t: on_days(price(t), limit=5).to_numpy()}, {t: np.ones(len(DAYS))})


SETS = {
    1: (yen, [{}, {"vix_entry": 30}, {"vix_exit": 15}, {"r5": -.01}, {"r20": .015, "hold": 30}, {"vix_entry": 20, "vix_exit": 16}]),
    2: (lowvol, [{}, {"vix_entry": 22}, {"vix_exit": 18, "days": 1}, {"sma": 100}, {"window": 60}, {"stop": 10}, {"ban": 20}]),
    3: (duration, [{}, {"dff_up": .12}, {"dff_up": .08}, {"vix_entry": 18}, {"hold": 20}, {"be_exit": 2.5}]),
    5: (month_turn, [{}, {"exit_session": 1}, {"exit_session": 2}, {"exit_session": 4}, {"exit_session": 5}]),
    6: (credit, [{}, {"widen": .002}, {"widen": .0035}, {"qs": .01, "qs_exit": .003}, {"dgs2": 3.5}, {"hold": 20}, {"leg": .05}, {"widen_exit": .005}]),
}
NEAR_4 = [{"skip": 10}, {"vol_window": 90}, {"vol_target": .08}, {"max_weight": .25}, {"mom_lookback": 189}, {"stop": .2}]


def desk(*args):
    return json.loads(subprocess.run([str(ROOT / "desk"), *args], capture_output=True, text=True, check=True).stdout)


def public(m):
    return {k: v for k, v in m.items() if k != "daily"}


def approved():
    """Idea 4 over the whole period, then the book the desk should hold if the mandate is applied by hand."""
    d = desk("show", "4")["backtests"][0]["result"]
    open_until(pd.Timestamp(d["whole"]["end"]) + pd.Timedelta(days=1))
    base, split = trend(), int((DAYS < HOLDOUT).sum())
    r = base["daily"]
    mine = {"whole": measure(r, RF), "in_sample": measure(r[:split], RF[:split]), "holdout": measure(r[split:], RF[split:])}
    pairs = [(d[k][m], mine[k][m]) for k in mine for m in ("sharpe", "annual_return", "annual_vol", "max_drawdown")]
    near = [trend(**p)["sharpe"] for p in NEAR_4]
    sharpes = [(d[k]["sharpe"], mine[k]["sharpe"]) for k in mine] + list(zip([n["sharpe"] for n in d["neighbours"]], near, strict=True))
    twice = trend(cost=2.0)["sharpe"]
    vol = float((r - RF).std(ddof=1) * math.sqrt(252))
    share = .25 * .10 / vol                                # mandate: one strategy may use a quarter of a 10% volatility budget
    held = {p["ticker"]: p["units"] for p in desk("portfolio", "show")["positions"]}
    last, cost, units = trend(weights_only=True), 0.0, {}
    for n, w in last.items():
        p = float(price(n).iloc[-1])
        units[n] = float(np.sign(w) * math.floor(abs(w) * share * 1e6 / p + .5))
        cost += abs(units[n]) * p * TRADE
    out = {**mine, "spy_holdout": measure(hold("SPY")["daily"][split:], RF[split:]), "entries": base["entries"], "neighbours": near, "sharpe_at_double_cost": twice, "desk_sharpe_at_double_cost": d["gates"][3]["value"],
           "desk_entries": d["entries"], "sharpe_pairs_desk_mine": sharpes, "max_abs_sharpe_gap": round(max(abs(a - b) for a, b in sharpes), 4),
           "max_abs_gap_other_measures": round(max(abs(a - b) for a, b in pairs), 4),
           "portfolio": {"allocation": round(share, 4), "units": units, "desk_units": held, "units_match": units == held, "cost_usd": round(cost, 2)}}
    open_until(HOLDOUT)
    return out


def main():
    global FIRST_DAY_INTEREST
    FIRST_DAY_INTEREST = False
    first_draft = {sid: [rule(**p)["sharpe"] for p in params] for sid, (rule, params) in SETS.items() if sid <= 3}
    FIRST_DAY_INTEREST = True
    out = {"window": [str(DAYS[0].date()), str(DAYS[-1].date()), len(DAYS)], "strategies": {}}
    for sid, (rule, params) in SETS.items():
        theirs = sorted(desk("show", str(sid))["backtests"][0]["result"]["trial_sharpes"])
        mine = [public(rule(**p)) for p in params]
        ranked = sorted(m["sharpe"] for m in mine)
        out["strategies"][sid] = {"base": mine[0], "independent_sharpes": [m["sharpe"] for m in mine], "desk_sharpes_sorted": [round(x, 3) for x in theirs],
                                  "independent_sorted": ranked, "max_abs_gap": round(max(abs(a - b) for a, b in zip(theirs, ranked, strict=True)), 4),
                                  **({"max_abs_gap_first_draft": round(max(abs(a - b) for a, b in zip(theirs, sorted(first_draft[sid]), strict=True)), 4)} if sid in first_draft else {})}
    out["buy_and_hold"] = {t: public(hold(t)) for t in ("SPY", "TLT")}
    # The desk's four-session variant misses its exit on the 5 December 2018 closure and stays long for a month.
    out["idea_5_exit_4"] = {"missed_exit": month_turn(4)["sharpe"], "closure_removed": month_turn(4, CLOSED[:2])["sharpe"]}
    out["idea_4"] = approved()
    (Path(__file__).parent / "results" / "replication.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
