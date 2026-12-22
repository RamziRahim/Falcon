"""
Failed breakdown of a support zone (sweep and reclaim), per docs/failed_breakdown_preregistration.md
(frozen 22 Dec 2026). Zones and visits come from backtesting/entry_at_exit.py unchanged.
"""
import numpy as np

from backtesting.entry_at_exit import MAX_DAYS, detect

BD_WIN = 10      # breakdown close must come within 10 sessions of the visit
MAX_RISK = 0.10  # skip if (entry - failed low) / entry > 10%


def setups(o, h, l, c, kind, W):
    out = []
    n = len(c)
    vis, _ = detect(o, h, l, c, kind, all_visits=True)
    for v in vis:
        t0, bot = v["idx"], v["level"]
        bd = next((t for t in range(t0, min(t0 + BD_WIN, n - 1) + 1) if c[t] < bot), None)
        if bd is None:
            continue
        rc = next((t for t in range(bd + 1, min(bd + W, n - 1) + 1) if c[t] > bot), None)
        if rc is None or rc + 1 >= n:
            continue
        fl = float(l[bd:rc + 1].min())
        e = rc + 1
        px = float(o[e])
        if px <= fl or (px - fl) / px > MAX_RISK:
            continue
        out.append({"kind": kind, "idx": e, "px": px, "stop": fl, "risk": (px - fl) / px, "bot": bot,
                    "depth": (bot - fl) / bot, "touch": v["touch"]})
    return out


def trade_exit(o, h, l, c, s_, rr):
    t0, n = s_["idx"], len(c)
    stop, px = s_["stop"], s_["px"]
    tgt = px + rr * (px - stop)
    for t in range(t0, n):
        if t - t0 >= MAX_DAYS:
            return t, o[t], "TIME"
        if l[t] <= stop:                                   # stop first (conservative inside a day)
            return t, (min(o[t], stop) if t > t0 else stop), "STOP"
        if h[t] >= tgt:
            return t, (max(o[t], tgt) if t > t0 else tgt), "TARGET"
    return None


def build(panel, kinds=("Z", "R"), wins=(5, 10)):
    out = {(k, w): [] for k in kinds for w in wins}
    O, H, L, C = (x.to_numpy(float) for x in (panel.open, panel.high, panel.low, panel.close))
    for j, e in enumerate(panel.close.columns):
        ok = np.isfinite(O[:, j]) & np.isfinite(H[:, j]) & np.isfinite(L[:, j]) & np.isfinite(C[:, j])
        idx = np.flatnonzero(ok)
        if len(idx) < 30:
            continue
        o, h, l, c = O[idx, j], H[idx, j], L[idx, j], C[idx, j]
        for k in kinds:
            for w in wins:
                for s_ in setups(o, h, l, c, k, w):
                    ex = {}
                    for rr, name in ((2, "R2"), (3, "R3")):
                        r = trade_exit(o, h, l, c, s_, rr)
                        ex[(None, name)] = None if r is None else (int(idx[r[0]]), float(r[1]), r[2])
                    out[(k, w)].append({"entity": e, "sess": int(idx[s_["idx"]]), "px": s_["px"], "level": s_["stop"],
                                        "risk": s_["risk"], "touch": 2, "target": None, "close_back": True,
                                        "depth": s_["depth"], "exits": ex})
    return out
