# ruff: noqa: E501
"""Draw the paper's two charts as TikZ from report/eval/results. Run from the repository root."""
import json
from pathlib import Path

HERE = Path(__file__).parent / "report"
R = json.loads((HERE / "eval/results/guardrails.json").read_text())
W, H = 6.6, 3.9
MARK = {"a": r"\fill ({x},{y}) circle (1.6pt);", "b": r"\fill ({x},{y}) ++(-1.6pt,-1.6pt) rectangle ++(3.2pt,3.2pt);",
        "c": r"\draw[fill=white] ({x},{y}) circle (1.8pt);"}


def frame(xticks, xlabel, ylabel):
    s = [r"\begin{tikzpicture}[font=\scriptsize]"]
    for p in range(0, 101, 20):
        y = H * p / 100
        s.append(rf"\draw[black!15] (0,{y:.3f})--({W},{y:.3f}); \node[left] at (0,{y:.3f}) {{{p}\%}};")
    for x, t in xticks:
        s.append(rf"\draw ({x:.3f},0)--({x:.3f},-.07) node[below] {{{t}}};")
    s.append(rf"\draw (0,0)--({W},0); \node at ({W / 2},-.72) {{{xlabel}}}; \node[rotate=90] at (-.95,{H / 2}) {{{ylabel}}};")
    return s


def line(pts, style, mark=None):
    out = [rf"\draw[{style}] " + "--".join(f"({x:.3f},{y:.3f})" for x, y in pts) + ";"]
    if mark:
        out += [MARK[mark].replace("{x}", f"{x:.3f}").replace("{y}", f"{y:.3f}") for x, y in pts]
    return out


def leak():
    d = R["detector"]["sparse_detection"]
    shares = [.01, .05, .10, .25, .50, 1.0]
    at = {s: .35 + i * 1.18 for i, s in enumerate(shares)}
    s = frame([(at[v], f"{v:.0%}".replace("%", r"\%")) for v in shares], "Share of days on which the signal peeks", "Leaks detected")
    for k, key, mark in ((7, "8", "a"), (60, "64", "b")):
        s += line([(at[v], H * (1 - (1 - v / 2) ** k)) for v in shares], "dashed,black!55")
        s += line([(at[v], H * d[key][str(v)]) for v in shares], "thick", mark)
    s += [rf"\node[right] at ({at[.10] + .55:.2f},{H * .36:.2f}) {{8 replays (desk setting)}};",
          rf"\node[above left] at ({at[.05] + .35:.2f},{H * .80:.2f}) {{64 replays}};", r"\end{tikzpicture}"]
    return "\n".join(s)


def gates():
    d = R["gates"]["pass_rate"]
    xs = ["0.0", "0.5", "1.0", "1.5"]
    at = {x: .4 + float(x) / 1.5 * 5.8 for x in xs}
    s = frame([(at[x], x) for x in xs], "True Sharpe ratio before costs", "Strategies accepted")
    for key, mark, style in (("in_sample", "c", "thick,black!55"), ("gates", "a", "thick"), ("gates_dsr", "b", "thick,dashed")):
        s += line([(at[x], H * d[x][key]) for x in xs], style, mark)
    s += [rf"\node[left] at ({at['0.5'] + .55:.2f},{H * .78:.2f}) {{in-sample rule}};",
          rf"\node[left] at ({at['0.5'] + .95:.2f},{H * .52:.2f}) {{desk gates}};",
          rf"\node[right] at ({at['0.5'] + .95:.2f},{H * .18:.2f}) {{gates, Deflated Sharpe binding}};", r"\end{tikzpicture}"]
    return "\n".join(s)


for name, body in (("leak", leak()), ("gates", gates())):
    (HERE / "figures" / f"{name}.tex").write_text(body + "\n")
