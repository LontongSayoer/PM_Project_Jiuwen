# ruff: noqa: E501
"""Two controlled tests of the backtest guardrails. Reads no real prices and no desk state.

A. Look-ahead detector: planted leaks and honest signals, plus leaks that act on only a few days.
B. Gates: simulated strategies whose true Sharpe ratio is known, judged by several rules.
Run from the repository root: .venv/bin/python report/eval/guardrails.py   (seeds are fixed)
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pmdesk.backtest import engine, stats  # noqa: E402
from pmdesk.settings import config  # noqa: E402

G = config("guardrails")
DAYS = pd.bdate_range("2008-01-01", periods=4700)          # about 18.7 years, like the desk's own windows
SPLIT = int(len(DAYS) * (1 - G["holdout_fraction"]))


def data_of(close):
    f = close.to_frame("TLT")
    return engine.Data(close=f, open=f, high=f, low=f, volume=f * 0 + 1e6)


LEAKY = {
    "tomorrow's return": lambda d, p: (d.close.shift(-1) > d.close).astype(float),
    "five days ahead": lambda d, p: (d.close.shift(-5) > d.close).astype(float),
    "full-sample mean": lambda d, p: (d.close > d.close.mean()).astype(float),
    "full-sample z-score": lambda d, p: ((d.close - d.close.mean()) / d.close.std()).clip(-1, 1),
    "full-sample rank": lambda d, p: d.close.rank(pct=True),
    "back-filled average": lambda d, p: d.close.rolling(50).mean().bfill().lt(d.close).astype(float),
    "centred average": lambda d, p: (d.close > d.close.rolling(21, center=True, min_periods=1).mean()).astype(float),
    "full-sample volatility": lambda d, p: (d.close.pct_change() / d.close.pct_change().std()).clip(0, 1),
}
HONEST = {
    "60-day momentum": lambda d, p: (d.close.pct_change(60) > 0).astype(float),
    "200-day average": lambda d, p: (d.close > d.close.rolling(200).mean()).astype(float),
    "5-day reversal": lambda d, p: (d.close.pct_change(5) < 0).astype(float),
    "expanding mean": lambda d, p: (d.close > d.close.expanding(60).mean()).astype(float),
    "volatility target": lambda d, p: (0.1 / (d.close.pct_change().rolling(20).std() * 252**0.5)).clip(0, 1),
    "drawdown rule": lambda d, p: (d.close / d.close.cummax() < 0.95).astype(float),
    "EWMA crossover": lambda d, p: (d.close.ewm(span=20, adjust=False).mean() > d.close.ewm(span=100, adjust=False).mean()).astype(float),
    "month-end hold": lambda d, p: d.close * 0 + (d.close.index.day.to_numpy()[:, None] >= 25),
}


def detector():
    rng = np.random.default_rng(1)
    d = data_of(pd.Series(100 * np.exp(np.cumsum(rng.normal(.0002, .01, 3500))), DAYS[:3500]))
    hit = {k: bool(engine.lookahead_violations(f, d, {}, ["TLT"], G["lookahead_checks"])) for group in (LEAKY, HONEST) for k, f in group.items()}

    def rare(share, seed, checks):
        """Honest momentum, except on a random share of days it peeks at tomorrow.

        No peeks in the first 300 days: the detector's first replay is the first active day, so a peek during
        warm-up would open the first position and be caught every time, overstating the detection rate.
        """
        days = pd.Series(np.random.default_rng(seed).random(3500) < share, DAYS[:3500])
        days.iloc[:300] = False

        def signal(x, p):
            base = (x.close.pct_change(60) > 0).astype(float)
            peek = (x.close.shift(-1) > x.close).astype(float)
            return base.where(~days.reindex(x.close.index).to_numpy()[:, None], peek)
        path = np.random.default_rng([7, seed]).normal(.0002, .01, 3500)     # a fresh price path per run
        fresh = data_of(pd.Series(100 * np.exp(np.cumsum(path)), DAYS[:3500]))
        return bool(engine.lookahead_violations(signal, fresh, {}, ["TLT"], checks))

    n = 400
    sparse = {str(c): {str(s): round(np.mean([rare(s, 100 + i, c) for i in range(n)]).item(), 3) for s in (.01, .05, .10, .25, .50, 1.0)} for c in (8, 64)}
    return {"leaky_caught": sum(hit[k] for k in LEAKY), "leaky": len(LEAKY), "honest_flagged": sum(hit[k] for k in HONEST), "honest": len(HONEST),
            "each": hit, "sparse_runs": n, "sparse_detection": sparse}


def one(job):
    """One simulated strategy and four near-copies. Positions flip in 20-day blocks; `true` is the Sharpe before costs."""
    true, seed = job
    rng = np.random.default_rng([int(true * 100), seed])
    n, blocks = len(DAYS), len(DAYS) // 20 + 1
    side = rng.choice([-1.0, 1.0], blocks)
    variants = [side] + [np.where(rng.random(blocks) < .2, rng.choice([-1.0, 1.0], blocks), side) for _ in range(4)]
    pos = [np.repeat(v, 20)[:n] for v in variants]
    earned = np.concatenate([[0, 0], pos[0][:-2]])          # engine: decided at t earns from t+2
    r = rng.standard_t(5, n) / np.sqrt(5 / 3) * .01 + true * .01 / np.sqrt(252) * earned
    close = pd.Series(100 * np.cumprod(1 + np.clip(r, -.2, .2)), DAYS).to_frame("TLT")
    rates = pd.DataFrame({"rf": 0.0}, DAYS)

    def run(p, m=1.0):
        return engine.simulate(close, pd.DataFrame({"TLT": .5 * p}, DAYS), rates, cost_multiple=m)
    runs = [run(p) for p in pos]
    whole = [stats.sharpe(x.net) for x in runs]
    ins = [stats.sharpe(x.net.iloc[:SPLIT]) for x in runs]
    b = int(np.argmax(ins))                                  # the researcher keeps the best in-sample variant
    out = stats.sharpe(runs[b].net.iloc[SPLIT:])
    s = runs[b]
    gates = {
        "holdout": out >= G["min_holdout_sharpe"],
        "ratio": ins[b] > 0 and out / ins[b] >= G["min_holdout_to_insample"],
        "cost": stats.sharpe(run(pos[b], G["cost_stress_multiple"]).net) > 0,
        "drawdown": -stats.drawdown(s.net).min() <= G["max_drawdown"],
        "trades": s.entries >= G["min_trades"],
        "nearby": np.mean([i > 0 for j, i in enumerate(ins) if j != b]) >= G["min_neighbours_profitable"],
    }
    dsr = stats.deflated_sharpe(s.net.iloc[:SPLIT], ins) >= G["min_deflated_sharpe"]
    return {"true": true, "naive": max(whole) >= .5, "in_sample": ins[b] >= .5, "gates": all(gates.values()), "gates_dsr": all(gates.values()) and dsr,
            **{f"g_{k}": bool(v) for k, v in gates.items()}}


def main():
    path = Path(__file__).parent / "results" / "guardrails.json"
    out = {"detector": detector()}
    print(json.dumps(out, indent=1), flush=True)
    per = 400
    with ProcessPoolExecutor(8) as pool:
        table = pd.DataFrame(pool.map(one, [(t, i) for t in (0.0, .5, 1.0, 1.5) for i in range(per)], chunksize=10))
    out["gates"] = {"per_level": per, "holdout_years": round((len(DAYS) - SPLIT) / 252, 2),
                    "pass_rate": {str(k): v for k, v in table.groupby("true").mean().round(4).T.to_dict().items()}}
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["gates"], indent=1))


if __name__ == "__main__":
    main()
