"""
Informational study (not a pre-registered test), IA 2026-11-29: after buying at a confirmed higher
low (weekly flip entries a and a2), how often does price dip again to form a *real* higher low
(a new confirmed weekly swing low below the entry but above the stop), and what happens next?

For every a / a2 setup (sig_idx = confirmation week close; entry = next session's open, only if the
open is above the stop, as run_flip does), followed for H weeks (13 and 26):
  straight   price trades above the breakout level (setup 'hh') before any new confirmed swing low
             below the entry and before the stop
  dip_bo     a new confirmed swing low forms below the entry but above the stop, then the
             breakout level is taken out before the stop
  dip_fail   the same dip, then the stop is hit first (or the horizon ends below the breakout)
  stop       the stop (1% under the setup's higher low) is hit with no real higher low first
  none       none of the above within H weeks
Stop/breakout tests use daily high/low; swing lows are weekly (k = 2), known only when confirmed.
Universe: point-in-time top 500 on the setup date. All history 2001-2026.

    PYTHONHASHSEED=0 python tools/higher_low_followthrough.py > data/higher_low_followthrough.txt
"""
import sys
sys.path.insert(0, ".")
import numpy as np
import pandas as pd

from backtesting.structure_flip import STOP_BUF, filter_signals, find_signals, monthly_uptrend, swing_lows, weekly_uptrend
TF = sys.argv[1] if len(sys.argv) > 1 else "W"          # "D": daily flips (k = 3) in a weekly FM uptrend, calendar-time limits
from tests.run_ethical_filter_history import load

panel = load("ALL", None)
s = panel.sessions
H = np.asarray(panel.high, float); L = np.asarray(panel.low, float); O = np.asarray(panel.open, float)
col = {e: j for j, e in enumerate(panel.high.columns)}
lows = swing_lows(panel, TF)
if TF == "D":
    first = find_signals(panel, "D", expiry=65, hl1_bars=130)
    second = find_signals(panel, "D", second=True, expiry=65, hl1_bars=130)
    fm = weekly_uptrend(panel, "FM")
else:
    first, second = find_signals(panel, "W"), find_signals(panel, "W", second=True)
    fm = monthly_uptrend(panel, "FM")
sets = {"a  (first higher low)": first, "a2 (second higher low)": second}
end = pd.Timestamp("2026-10-30")
nmax = int(np.searchsorted(s, end, side="right"))


def classify(sg, weeks):
    j = col[sg["entity"]]
    i0 = sg["sig_idx"] + 1
    if i0 >= nmax or not np.isfinite(O[i0, j]):
        return None
    if sg["entity"] not in panel.universe_on(s[sg["sig_idx"]]):
        return None
    entry, stop, bo = O[i0, j], sg["hl"] * (1 - STOP_BUF), sg["hh"]
    if entry <= stop:
        return None
    last = min(nmax - 1, i0 + weeks * 5)
    if last <= i0 + 5:
        return None
    dips = [(ci, lv) for ci, lv in lows.get(sg["entity"], ()) if i0 <= ci <= last and stop < lv < entry]
    dip_at = dips[0][0] if dips else None
    # a swing low below the stop also counts as the stop being hit (via daily lows below)
    for i in range(i0, last + 1):
        lo, hi = L[i, j], H[i, j]
        if np.isfinite(lo) and lo <= stop:
            return "dip_fail" if dip_at is not None and dip_at <= i else "stop"
        if np.isfinite(hi) and hi > bo:
            return "dip_bo" if dip_at is not None and dip_at < i else "straight"
    return "dip_fail" if dip_at is not None else "none"


KEYS = ["straight", "dip_bo", "dip_fail", "stop", "none"]
print(f"Informational study ({TF}), all top-500 stocks, setups 2001-2026 (horizon from entry).")
for weeks in ((13, 26) if TF == "W" else (2, 4, 13)):
    print(f"\n=== horizon {weeks} weeks ===")
    for filt in ("no filter", "10-period rising average (FM)"):
        for name, sigs in sets.items():
            ss = sigs if filt == "no filter" else filter_signals(sigs, fm)
            c = pd.Series([classify(x, weeks) for x in ss]).dropna().value_counts()
            n = int(c.sum())
            dip = c.get("dip_bo", 0) + c.get("dip_fail", 0)
            print(f"{filt:31s} {name:24s} n {n:5d} | " + " | ".join(f"{k} {100 * c.get(k, 0) / n:4.1f}%" for k in KEYS)
                  + f" || dipped to a real higher low {100 * dip / n:4.1f}%, of which broke out {100 * c.get('dip_bo', 0) / max(dip, 1):4.1f}%")
