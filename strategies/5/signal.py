"""Signal for strategy 5: Turn-of-the-month SPY long: harvest the month-end liquidity premium in US large caps"""

import numpy as np
import pandas as pd


def signal(data, params):
    """Long SPY from the close of the last US session of each calendar month through the
    close of the exit_session-th US session of the next month; flat in cash otherwise.

    Calendar rules use data.schedule (scheduled NYSE sessions, published ahead, running a
    year past the data) - never the last data row. The engine trades a target dated t at the
    close of session t+1 and that position first earns the return of session t+2, so to be
    long from the close of entry session E the target is set on the session before E, and to
    be flat from the close of exit session X the target is set on the session before X.
    """
    exit_session = int(params.get("exit_session", 3))
    sched = data.schedule
    calendar = data.close.index

    pos = pd.Series(np.arange(len(sched)), index=sched)
    ym = pd.Series(sched.to_period("M"), index=sched)
    months = ym.unique()

    targets = {}
    for i in range(len(months) - 1):
        m, nxt = months[i], months[i + 1]
        sessions_m = ym[ym == m].index
        sessions_n = ym[ym == nxt].index
        if len(sessions_n) < exit_session:
            continue
        entry = sessions_m[-1]                # last scheduled US session of month m
        exit_ = sessions_n[exit_session - 1]  # exit_session-th scheduled US session of next month
        entry_t = sched[pos[entry] - 1] if pos[entry] >= 1 else None
        exit_t = sched[pos[exit_] - 1] if pos[exit_] >= 1 else None
        if entry_t is not None and entry_t in calendar:
            targets[entry_t] = 1.0
        if exit_t is not None and exit_t in calendar:
            targets[exit_t] = 0.0

    if not targets:
        return pd.DataFrame({"SPY": 0.0}, index=calendar[:1])
    out = pd.DataFrame({"SPY": 1.0}, index=sorted(targets))
    flat = [d for d, w in targets.items() if w == 0.0]
    out.loc[flat, "SPY"] = 0.0
    return out
