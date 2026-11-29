"""
Informational study (IA 2026-11-29): after a flip breakout fills (entries b / b2: buy-stop above the
setup's 'hh', filled the first session high > hh before the setup is cancelled; fill = max(open, hh)),
how often does price come back within N sessions to
  retest  below the breakout level (low < hh) but staying above the higher low
  to_hl   down to the higher low (low <= hl) but not through the stop (hl - 1%)
  stop    through the stop
  held    never back below the breakout level
    PYTHONHASHSEED=0 python tools/breakout_pullback.py > data/breakout_pullback.txt
"""
import sys
sys.path.insert(0, ".")
import numpy as np
import pandas as pd
from backtesting.structure_flip import STOP_BUF, filter_signals, find_signals, monthly_uptrend, weekly_uptrend
from tests.run_ethical_filter_history import load

panel = load("ALL", None)
s = panel.sessions
H = np.asarray(panel.high, float); L = np.asarray(panel.low, float); O = np.asarray(panel.open, float)
col = {e: j for j, e in enumerate(panel.high.columns)}
nmax = int(np.searchsorted(s, pd.Timestamp("2026-10-30"), side="right"))
CASES = {
    "weekly": ({"b": find_signals(panel, "W"), "b2": find_signals(panel, "W", second=True)}, monthly_uptrend(panel, "FM")),
    "daily": ({"b": find_signals(panel, "D", expiry=65, hl1_bars=130),
               "b2": find_signals(panel, "D", second=True, expiry=65, hl1_bars=130)}, weekly_uptrend(panel, "FM")),
}


def outcome(sg, n):
    j = col[sg["entity"]]
    if sg["entity"] not in panel.universe_on(s[sg["sig_idx"]]):
        return None
    hl, hh, stop = sg["hl"], sg["hh"], sg["hl"] * (1 - STOP_BUF)
    for i in range(sg["sig_idx"] + 1, min(nmax, sg["cancel_idx"] + 1)):
        if np.isfinite(H[i, j]) and H[i, j] > hh:
            fill = max(O[i, j], hh) if np.isfinite(O[i, j]) else hh
            if fill <= stop:
                return None
            last = min(nmax - 1, i + n)
            if last < i + n:
                return None
            lo_same = L[i, j] if (np.isfinite(O[i, j]) and O[i, j] < hh) else np.inf   # same-day low before the fill is not a pullback
            lo = np.nanmin(np.r_[L[i + 1:last + 1, j], lo_same]) if last > i else np.inf
            if lo <= stop:
                return "stop"
            if lo <= hl:
                return "to_hl"
            dd = (fill - lo) / fill
            return "held" if lo >= hh else ("r<2" if dd < 0.02 else ("r2-5" if dd < 0.05 else "r5+"))
    return None


print("Informational study, all top-500 stocks, breakouts 2001-2026. Counted N sessions after the fill session.")
for tf, (sets, fm) in CASES.items():
    for n in (10,):
        for filt in ("no filter", "FM trend filter"):
            for en, sigs in sets.items():
                ss = sigs if filt == "no filter" else filter_signals(sigs, fm)
                c = pd.Series([outcome(x, n) for x in ss]).dropna().value_counts()
                t = int(c.sum())
                print(f"{tf:6s} {filt:16s} {en:3s} n {t:5d} | " + " | ".join(f"{k} {100*c.get(k,0)/t:4.1f}%" for k in ("held", "r<2", "r2-5", "r5+", "to_hl", "stop")))
