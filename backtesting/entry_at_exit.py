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


def detect(o, h, l, c, kind):
    n = len(c)
    out = []
    if kind in ("Z", "R"):
        sw = set(swing_points(h if kind == "R" else l, kind == "R"))
        if kind == "R":                                   # only range tops: highest high of the prior R_TOP sessions
            sw = {j for j in sw if j >= R_TOP and h[j] >= np.nanmax(h[j - R_TOP:j])}
        zones = []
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
                    if o[t] >= z["bot"]:
                        out.append({"kind": kind, "idx": t, "px": float(min(o[t], z["top"])), "level": z["bot"],
                                    "top": z["top"], "touch": z["touch"], "target": z["peak"], "born": z["born"]})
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
                else:
                    if not any(z["alive"] and not z["flipped"] and z["bot"] <= h[j] <= z["top"] * (1 + MAX_H)
                               for z in zones):
                        zones.append(_new_zone(j, o, h, l, c, True))
        return out, zones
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
