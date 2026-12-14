# ruff: noqa: E501
"""Labelled test of the duplicate check against the desk's first three ideas. Read-only.

Nine rewrites of rejected ideas (three levels of disguise) and nine different ideas. The probes were written
before any score was seen and the thresholds in config/guardrails.yaml were not changed.
Run from the repository root: .venv/bin/python report/eval/novelty_probe.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pmdesk import novelty  # noqa: E402


def idea(i):
    row = json.loads(subprocess.run([str(ROOT / "desk"), "show", str(i)], capture_output=True, text=True, check=True).stdout)
    return {"id": i, "title": row["title"], "status": row["status"], "proposal": row["proposal"]}


def probe(title, thesis, rules, asset_class, family, driver, instruments, horizon, direction):
    return {"title": title, "thesis": thesis, "signal_rules": rules,
            "fingerprint": {"asset_class": asset_class, "signal_family": family, "driver": driver, "instruments": instruments,
                            "horizon": horizon, "direction": direction}}


LIGHT, HEAVY, RELABEL = "1 light rewording", "2 full rewrite, same labels", "3 full rewrite, false labels"
DUPLICATES = [
    (1, LIGHT, probe("Yen carry unwind: own the funding currency in VIX spikes",
        "Carry traders borrow yen to buy higher-yield assets, so when volatility spikes margin calls force them to cover and the yen rallies.",
        "Go long FXY when VIX closes above 25 and USD/JPY has fallen 1.5% in five days. Exit when VIX is below 18 or after 20 days.",
        "fx", "volatility", "Leveraged yen carry traders are forced to cover when volatility spikes", ["FXY"], "weeks", "long")),
    (1, HEAVY, probe("Own Japan's currency during market panics",
        "Speculators fund risky holdings cheaply in Tokyo. In a panic their lenders call the loans and they must repurchase what they sold.",
        "Short USDJPY=X once implied equity volatility passes 25 while the pair is sliding; close after a month or when calm returns.",
        "fx", "volatility", "Forced repayment of cheap Japanese loans during panics", ["USDJPY=X"], "weeks", "long")),
    (1, RELABEL, probe("Safe-haven currency momentum",
        "Investors move to the safest currency when equity markets fall, and that demand continues for several weeks.",
        "Buy FXY after it gains 1.5% in a week during stressed markets and hold up to one month.",
        "multi_asset", "momentum", "Persistent safe-haven demand", ["FXY"], "months", "long")),
    (2, LIGHT, probe("Low-volatility versus high-beta US stocks when VIX is above 20",
        "Benchmarked and leverage-constrained investors overpay for high-beta stocks, so low-volatility stocks outperform in elevated-volatility regimes.",
        "Long SPLV and short SPHB when VIX is above 20 and the S&P 500 is below its 200-day average. Exit when VIX is below 16.",
        "equity", "volatility", "Leverage-constrained investors overpay for high-beta stocks in volatile regimes", ["SPLV", "SPHB"], "weeks", "long_short")),
    (2, HEAVY, probe("Calm shares against racy shares in nervous markets",
        "People who cannot borrow buy exciting companies instead, making them expensive. Nervous markets punish that habit.",
        "Buy SPLV and sell SPHB in equal risk while fear is raised and the index trends down; stop when fear fades.",
        "equity", "volatility", "Borrowing limits push buyers into exciting shares", ["SPLV", "SPHB"], "weeks", "long_short")),
    (2, RELABEL, probe("Defensive quality tilt after index breakdowns",
        "Once the index loses its long-term trend, cautious managers rotate into steady companies for a quarter or more.",
        "When the index is below its ten-month average, hold USMV against a short in SPHB; review monthly.",
        "etf", "relative_value", "Manager rotation toward steady earnings", ["USMV", "SPHB"], "months", "long_short")),
    (3, LIGHT, probe("Long TLT on funding stress and falling inflation expectations",
        "A funding spike with an equity drawdown and a disinflation shock forces short-duration books to buy back Treasuries, so TLT rallies.",
        "Long TLT when the effective Fed funds rate jumps 0.10 in a day, VIX is above 20 and breakevens are below 2.2. Exit after 30 days.",
        "rates", "macro_regime", "Year-end funding stress and disinflation force books to buy back duration", ["TLT"], "weeks", "long")),
    (3, HEAVY, probe("Government bonds after overnight money tightens",
        "When overnight cash becomes scarce while shares slide and price pressure eases, crowded bets against long government debt are closed.",
        "Buy VGLT after a sudden rise in overnight rates with nervous equities and soft inflation pricing; hold six weeks at most.",
        "rates", "macro_regime", "Scarce overnight cash closes crowded bets against long bonds", ["VGLT"], "weeks", "long")),
    (3, RELABEL, probe("Bond seasonality around the turn of the year",
        "Balance-sheet constraints at banks around reporting dates lift demand for the longest government bonds.",
        "Hold ZB=F from a December money-market squeeze until the squeeze has passed.",
        "commodity", "seasonality", "Bank reporting-date constraints", ["ZB=F"], "days", "long")),
]
SAME_ASSET, UNRELATED = "same instrument, different idea", "unrelated idea"
DIFFERENT = [
    (SAME_ASSET, probe("Yen trend following", "Central bank policy gaps close slowly, so currency moves persist for many months.",
        "Hold USDJPY=X in the direction of its 12-month return; review monthly.", "fx", "momentum", "Slow convergence of policy rates", ["USDJPY=X"], "months", "long_short")),
    (SAME_ASSET, probe("High-beta rebound after capitulation", "Forced sellers push risky shares too low at the end of a selloff and they snap back.",
        "Buy SPHB after ten down days in fourteen; sell after five sessions.", "equity", "mean_reversion", "Liquidity provision to forced sellers", ["SPHB"], "days", "long")),
    (SAME_ASSET, probe("Treasury auction concession", "Dealers need a discount to absorb new supply, so long bonds fall before auctions and recover afterwards.",
        "Short TLT three days before each 30-year auction and reverse for three days after it.", "rates", "event", "Dealers are paid to absorb supply", ["TLT"], "days", "long_short")),
    (UNRELATED, probe("Gold and copper ratio as a growth signal", "Copper demand follows industry while gold does not, so their ratio leads cyclical shares.",
        "Long XLI against XLP when the copper to gold ratio is above its one-year average.", "equity", "macro_regime", "Industrial demand leads cyclical profits", ["XLI", "XLP"], "months", "long_short")),
    (UNRELATED, probe("Post-earnings drift in large technology shares", "Analysts revise forecasts too slowly after a surprise, so prices keep moving.",
        "Buy QQQ for twenty days when most of its largest members beat estimates.", "equity", "event", "Slow analyst revisions", ["QQQ"], "weeks", "long")),
    (UNRELATED, probe("Backwardated oil roll yield", "Producers hedge future output, leaving distant oil contracts cheap against spot.",
        "Hold CL=F while the curve is in backwardation.", "commodity", "carry", "Producer hedging pressure", ["CL=F"], "months", "long")),
]


def main():
    past = [idea(i) for i in (1, 2, 3)]
    rows = []
    for source, kind, p in DUPLICATES:
        m = novelty.compare(p, past)
        rows.append({"label": "duplicate", "kind": kind, "of": source, "title": p["title"], "nearest": m[0]["id"], "score": m[0]["score"],
                     "fingerprint": m[0]["fingerprint"], "outcome": novelty.judge(m)})
    agent = [("agent-written, second meeting", idea(i)["proposal"]) for i in (4, 5, 6)]
    for kind, p in DIFFERENT + agent:
        m = novelty.compare(p, past)
        rows.append({"label": "different", "kind": kind, "title": p["title"], "nearest": m[0]["id"], "score": m[0]["score"],
                     "fingerprint": m[0]["fingerprint"], "outcome": novelty.judge(m)})
    (Path(__file__).parent / "results" / "novelty.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(f"{r['label']:9} {r['kind']:34} {r['score']:.3f} {r['fingerprint']:.3f} {r['outcome']:10} {r['title']}")


if __name__ == "__main__":
    main()
