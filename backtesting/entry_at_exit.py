"""
Trader Sasi "Entry at Exit", daily swing version (DRAFT, docs/entry_at_exit_preregistration.md).

detect(o, h, l, c, kind, ...) works on one stock's daily arrays and returns setups, each:
  {kind, idx (entry session), px (entry price), level (zone bottom / line), top, touch, target,
   line (slope, intercept) for trendlines}
Levels:
  Z  support zone built from prior daily swing lows (k = 3), at most 3% tall
  R  old resistance: zone from a prior swing high that price has closed above
  T  support trendline through two prior daily swing lows that no daily close has cut
Entry: price has rallied >= ARM above the level since the last visit, then a day's low reaches
the level: buy at min(open, level top). No entry if the open is already below the zone bottom.
"""
import numpy as np

K = 3            # daily swing: 3 sessions each side
MAX_H = 0.03     # zone height cap (3%)
MIN_H = 0.005    # zone height floor (0.5%)
ARM = 0.05       # rally needed above the level before a visit counts as a new touch
LOOK = 250       # sessions a level stays usable after its last touch
T_GAP = 10       # minimum sessions between the two trendline anchor lows
T_SLOPE = 0.005  # trendline may rise at most 0.5% of the first anchor low per session
R_TOP = 60       # a resistance swing high must be the highest high of the prior 60 sessions
DIE = 0.02       # a level is dead once a daily close is more than 2% below it


def swing_points(x, high):
    n, out = len(x), []
    for j in range(K, n - K):
        nb = np.r_[x[j - K:j], x[j + 1:j + 1 + K]]
        if np.isfinite(x[j]) and ((high and (x[j] > nb).all()) or (not high and (x[j] < nb).all())):
            out.append(j)
    return out


def _new_zone(j, o, h, l, c, high):
    if high:          # resistance: top = high, bottom = body top (0.5%-3% below)
        hi = h[j]
        lo = min(max(max(o[j], c[j]), hi * (1 - MAX_H)), hi * (1 - MIN_H))
    else:             # support: bottom = low, top = body bottom (0.5%-3% above)
        lo = l[j]
        hi = max(min(min(o[j], c[j]), lo * (1 + MAX_H)), lo * (1 + MIN_H))
    return {"bot": lo, "top": hi, "touch": 1, "last": j, "armed": False, "alive": True,
            "flipped": not high, "born": j, "peak": -np.inf, "lows": [j]}


def detect(o, h, l, c, kind, all_visits=False):
    """all_visits=True also reports zone visits that opened below the zone bottom (flag gap_below); default unchanged."""
    n = len(c)
    out = []
    if kind in ("Z", "R"):
        sw = set(swing_points(h if kind == "R" else l, kind == "R"))
        if kind == "R":                                   # only range tops: highest high of the prior R_TOP sessions
            sw = {j for j in sw if j >= R_TOP and h[j] >= np.nanmax(h[j - R_TOP:j])}
        zones, allz = [], []
        for t in range(n):
            if not np.isfinite(c[t]):
                continue
            j = t - K                                     # swing point confirmed at today's close
            # 1) today's trading against existing zones (known before today's close)
            for z in zones:
                if not z["alive"] or not z["flipped"]:
                    continue
                if t - z["last"] > LOOK:
                    z["alive"] = False
                    continue
                if z["armed"] and l[t] <= z["top"]:       # a visit = a new touch
                    z["touch"] += 1
                    z["armed"] = False
                    z["last"] = t
                    if o[t] >= z["bot"] or all_visits:
                        out.append({"kind": kind, "idx": t, "px": float(min(o[t], z["top"])), "level": z["bot"],
                                    "top": z["top"], "touch": z["touch"], "target": z["peak"], "born": z["born"],
                                    "gap_below": bool(o[t] < z["bot"])})
                    z["peak"] = -np.inf
                elif not z["armed"] and z["touch"] >= 1:
                    if l[t] < z["bot"] and z["top"] / l[t] <= 1 + MAX_H:
                        z["bot"] = l[t]                    # a visit's wick widens the zone, within 3%
                if h[t] >= z["top"] * (1 + ARM):
                    z["armed"] = True
                z["peak"] = max(z["peak"], h[t])
                if c[t] < z["bot"] * (1 - DIE):            # support broken decisively: level is dead
                    z["alive"] = False
            # 2) resistance zones flip into support on a close above their top
            if kind == "R":
                for z in zones:
                    if z["alive"] and not z["flipped"] and c[t] > z["top"]:
                        z.update(flipped=True, last=t, peak=h[t])
                        z["armed"] = h[t] >= z["top"] * (1 + ARM)
                    elif z["alive"] and not z["flipped"] and t - z["born"] > LOOK:
                        z["alive"] = False
            if any(not z["alive"] for z in zones):       # drop dead levels (behaviour unchanged, faster)
                zones = [z for z in zones if z["alive"]]
            # 3) a newly confirmed swing point
            if j >= 0 and j in sw:
                if kind == "Z":
                    hit = [z for z in zones if z["alive"]
                           and max(z["top"], l[j]) / min(z["bot"], l[j]) <= 1 + MAX_H]
                    if hit:                                # already part of a zone (that visit's low)
                        z = hit[0]
                        z["bot"] = min(z["bot"], l[j])
                        if j not in z["lows"]:
                            z["lows"].append(j)
                    else:
                        z = _new_zone(j, o, h, l, c, False)
                        z["peak"] = h[j:t + 1].max()
                        z["armed"] = z["peak"] >= z["top"] * (1 + ARM)
                        z["last"] = j
                        zones.append(z)
                        allz.append(z)
                else:
                    if not any(z["alive"] and not z["flipped"] and z["bot"] <= h[j] <= z["top"] * (1 + MAX_H)
                               for z in zones):
                        z = _new_zone(j, o, h, l, c, True)
                        zones.append(z)
                        allz.append(z)
        return out, allz
    # Trendline
    lows = swing_points(l, False)
    line, out, lines = None, [], []
    for t in range(n):
        if not np.isfinite(c[t]):
            continue
        if line is not None and t - line["last"] > LOOK:  # untouched for a year: forget it
            line["end"] = t
            line = None
        if line is not None:
            v = line["a"] + line["b"] * t
            if line["armed"] and l[t] <= v:
                line["touch"] += 1
                line["last"] = t
                line["armed"] = False
                if o[t] >= v:                            # opened below the line: no trade
                    out.append({"kind": "T", "idx": t, "px": float(min(o[t], v)), "level": v, "top": v,
                                "touch": line["touch"], "target": line["peak"], "line": (line["a"], line["b"]),
                                "born": line["j1"]})
                line["peak"] = -np.inf
            if h[t] >= v * (1 + ARM):
                line["armed"] = True
            line["peak"] = max(line["peak"], h[t])
            if c[t] < v * (1 - DIE):
                line["end"] = t
                line = None
        j2 = t - K
        if j2 in lows and line is None:                 # a line lives until broken; then the next one is drawn
            cands = [j1 for j1 in lows if j2 - LOOK <= j1 <= j2 - T_GAP and l[j1] < l[j2]]
            best = None
            for j1 in cands:                               # earliest (longest) valid rising line
                b = (l[j2] - l[j1]) / (j2 - j1)
                if b > T_SLOPE * l[j1]:
                    continue
                a = l[j1] - b * j1
                seg = np.arange(j1, t + 1)
                mid = np.arange(j1, j2 + 1)
                if np.all(c[seg] >= a + b * seg - 1e-9) and np.any(h[mid] >= (a + b * mid) * (1 + ARM)):
                    best = (j1, a, b)
                    break
            if best:
                j1, a, b = best
                pk = h[j2:t + 1].max()
                line = {"j1": j1, "j2": j2, "a": a, "b": b, "touch": 2, "peak": pk, "last": j2, "made": t,
                        "armed": pk >= (a + b * t) * (1 + ARM), "end": None}
                lines.append(line)
    return out, lines


# ---------------------------------------------------------------- exits and portfolio (frozen 2026-12-20)
MAX_DAYS = 65    # time limit: sell at the next open after 65 sessions
SLOTS = 20


def level_at(s_, t):
    """Loss-exit level on compact day t: zone bottom fixed at entry (Z, R) or the line's value (T)."""
    if s_["kind"] == "T":
        a, b = s_["line"]
        return a + b * t
    return s_["level"]


def trade_exit(o, h, l, c, sw_lows, s_, buf, mode):
    """Exit of one setup on the stock's own (compact) days: (day, price, reason) or None if the data ends
    first (the portfolio's delisting rule then applies). sw_lows: sorted swing-low bar indices."""
    t0, n = s_["idx"], len(c)
    trail = -np.inf
    p = int(np.searchsorted(sw_lows, t0 - K + 1))   # swing lows confirmed after the entry day's open
    for t in range(t0, n):
        if t > t0:
            if t - t0 >= MAX_DAYS:
                return t, o[t], "TIME"
        if mode == "TGT" and h[t] >= s_["target"]:
            gap = t > t0 and o[t] > s_["target"]
            return t, (o[t] if gap else s_["target"]), "TARGET"
        lvl = level_at(s_, t)
        if mode == "TRL":
            while p < len(sw_lows) and sw_lows[p] + K < t:      # confirmed before today
                if sw_lows[p] >= t0 and l[sw_lows[p]] > max(lvl, trail):
                    trail = l[sw_lows[p]]
                p += 1
            lvl = max(lvl, trail)
        if c[t] < lvl * (1 - buf):
            if t + 1 < n:
                return t + 1, o[t + 1], "CLOSE_BELOW"
            return None
    return None


def build(panel, kinds=("Z", "R", "T")):
    """Setups for every stock in the panel, on session indices, with each variant's exit precomputed.
    Returns {kind: [setup, ...]}; setup has entity, sess (entry session), px, risk, touch, exits{(buf, mode)}."""
    out = {k: [] for k in kinds}
    O, H, L, C = (x.to_numpy(float) for x in (panel.open, panel.high, panel.low, panel.close))
    for j, e in enumerate(panel.close.columns):
        ok = np.isfinite(O[:, j]) & np.isfinite(H[:, j]) & np.isfinite(L[:, j]) & np.isfinite(C[:, j])
        idx = np.flatnonzero(ok)
        if len(idx) < 30:
            continue
        o, h, l, c = O[idx, j], H[idx, j], L[idx, j], C[idx, j]
        sw = np.array(swing_points(l, False), dtype=int)
        for kind in kinds:
            sig, _ = detect(o, h, l, c, kind)
            for s_ in sig:
                lv = level_at(s_, s_["idx"])
                ex = {}
                for buf in (0.0, 0.01, 0.02):
                    for mode in ("TGT", "TRL"):
                        r = trade_exit(o, h, l, c, sw, s_, buf, mode)
                        ex[(buf, mode)] = None if r is None else (int(idx[r[0]]), float(r[1]), r[2])
                out[kind].append({"entity": e, "sess": int(idx[s_["idx"]]), "px": s_["px"], "level": lv,
                                  "risk": (s_["px"] - lv) / s_["px"], "touch": s_["touch"], "target": s_["target"],
                                  "close_back": bool(c[s_["idx"]] >= lv), "exits": ex})
    return out


def run_eae(panel, start, end, setups, buf, mode, max_touch, trend, cost=None, stats=None):
    """Portfolio per docs/entry_at_exit_preregistration.md. trend: monthly_uptrend(panel, "FM")."""
    from backtesting.pit_strategies import CostModel, Ledger, _adv, _delisting_exits, _result
    ledger = Ledger(cost or CostModel())
    st = stats if stats is not None else {}
    sessions = panel.sessions
    by_day = {}
    for s_ in setups:
        if s_["touch"] < 2 or (max_touch and s_["touch"] > max_touch):
            continue
        by_day.setdefault(s_["sess"], []).append(s_)
    for i, day in enumerate(sessions):
        if day < start or day > end:
            continue
        _delisting_exits(panel, ledger, i, day)
        opens, closes = panel.open.iloc[i], panel.close.iloc[i]
        for e in list(ledger.shares):                       # exits due today (opens and intraday targets)
            x = ledger.meta[e]["exit"]
            if x is not None and x[0] == i:
                ledger.sell(day, e, x[1], _adv(panel, i, e), x[2])
        todays = by_day.get(i, [])
        if todays:
            uni = panel.universe_on(day)
            cand = []
            for s_ in todays:
                e = s_["entity"]
                if e not in uni or e in ledger.shares:
                    continue
                t = trend.get(e)
                if t is None:
                    continue
                ends, up = t
                k = np.searchsorted(ends, i - 1, side="right") - 1
                if k < 0 or not up[k]:
                    continue
                cand.append(s_)
            st["signals"] = st.get("signals", 0) + len(cand)
            cand.sort(key=lambda s_: (s_["risk"], str(s_["entity"])))
            for s_ in cand:
                e = s_["entity"]
                if e in ledger.shares:
                    continue
                if len(ledger.shares) >= SLOTS:
                    st["slot_full_skips"] = st.get("slot_full_skips", 0) + 1
                    continue
                eq_now = ledger.cash + sum(ledger.value(x, opens) for x in ledger.shares)
                x = s_["exits"][(buf, mode)]
                if ledger.buy(day, e, s_["px"], min(eq_now / SLOTS, ledger.cash * 0.995), _adv(panel, i, e),
                              {"exit": x, "entry_idx": i}):
                    st["entries"] = st.get("entries", 0) + 1
                    st["risk_sum"] = st.get("risk_sum", 0.0) + s_["risk"]
                    st["close_back"] = st.get("close_back", 0) + s_["close_back"]
                    st[f"touch_{min(s_['touch'], 5)}"] = st.get(f"touch_{min(s_['touch'], 5)}", 0) + 1
                    if x is not None:
                        st["hold_sum"] = st.get("hold_sum", 0) + (x[0] - i)
                        st["closed"] = st.get("closed", 0) + 1
                    if x is not None and x[0] == i:              # target reached on the entry day
                        ledger.sell(day, e, x[1], _adv(panel, i, e), x[2])
        ledger.mark(day, closes)
    return _result(ledger)
