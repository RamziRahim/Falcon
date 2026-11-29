"""
Weekly-uptrend pullback flip (IA 2026-11-29, defaults agreed; draft detector for visual validation,
not yet a frozen test):

  Weekly context, as of the last completed week before the flip day:
    last two confirmed weekly swing highs rising and last two confirmed weekly swing lows rising
    (weekly swings k = 2); WL = the last confirmed weekly swing low.
  Daily pullback (daily swings k = DK):
    PH = a confirmed daily swing high that is the highest high of the PH_LOOKBACK sessions before it;
    after PH, at least two lower highs and two lower lows: the last two confirmed daily swing highs
    after (and including) PH fall (DH1 > DH2) and the last two confirmed daily swing lows after PH fall
    (DL1 > DL2); PL = the lowest low from PH to the flip day.
    PL stays above WL (the weekly higher low holds); depth (PH - PL) / PH in [MIN_DEPTH, MAX_DEPTH];
    PH to flip day between MIN_LEN and MAX_LEN sessions.
  Flip: the first daily close above DH2 (the last lower high). One setup per PH.
  Entry: next session's open. Stop: 1% below PL.
"""
import numpy as np
import pandas as pd

from backtesting.structure_flip import _swings

DK, WK = 3, 2
PH_LOOKBACK = 60
MIN_DEPTH, MAX_DEPTH = 0.03, 0.25
MIN_LEN, MAX_LEN = 10, 50
STOP_BUF = 0.01


def _weekly_context(panel):
    """{entity: (conf_idx array, uptrend bool array, last weekly swing low array)} indexed by the
    daily session at which each weekly swing state becomes known (end of the confirming week)."""
    s = panel.sessions
    per = s.to_period("W-SUN")
    h = panel.high.groupby(per).max(); l = panel.low.groupby(per).min()
    end = pd.Series(np.arange(len(s)), index=s).groupby(per).max().reindex(h.index).to_numpy()
    out = {}
    H, L = h.to_numpy(float), l.to_numpy(float)
    for j, e in enumerate(h.columns):
        ok = np.isfinite(H[:, j]) & np.isfinite(L[:, j])
        idx = np.flatnonzero(ok)
        if len(idx) < 10:
            continue
        hh, ll, en = H[idx, j], L[idx, j], end[idx]
        sh = {q + WK: q for q in _swings(hh, WK, True)}
        sl = {q + WK: q for q in _swings(ll, WK, False)}
        highs, lows, conf, up, wl = [], [], [], [], []
        for b in range(len(hh)):
            changed = False
            if b in sh:
                highs.append(hh[sh[b]]); changed = True
            if b in sl:
                lows.append(ll[sl[b]]); changed = True
            if changed:
                conf.append(int(en[b]))
                up.append(len(highs) >= 2 and len(lows) >= 2 and highs[-1] > highs[-2] and lows[-1] > lows[-2])
                wl.append(lows[-1] if lows else np.nan)
        out[e] = (np.array(conf, int), np.array(up, bool), np.array(wl, float))
    return out


def find_pullback_flips(panel, start=None, end=None):
    s = panel.sessions
    O, H, L, C = (np.asarray(x, float) for x in (panel.open, panel.high, panel.low, panel.close))
    wctx = _weekly_context(panel)
    i_lo = 0 if start is None else int(np.searchsorted(s, pd.Timestamp(start)))
    i_hi = len(s) if end is None else int(np.searchsorted(s, pd.Timestamp(end), side="right"))
    sigs = []
    for j, e in enumerate(panel.high.columns):
        if e not in wctx:
            continue
        conf, up, wl = wctx[e]
        hh, ll, cc = H[:, j], L[:, j], C[:, j]
        ok = np.isfinite(hh) & np.isfinite(ll) & np.isfinite(cc)
        idx = np.flatnonzero(ok)
        if len(idx) < PH_LOOKBACK + 20:
            continue
        hv, lv, cv = hh[idx], ll[idx], cc[idx]
        sh = {q + DK: q for q in _swings(hv, DK, True)}
        sl = {q + DK: q for q in _swings(lv, DK, False)}
        conf_highs, conf_lows = [], []           # swing bar positions, in confirmation order
        used = set()
        for b in range(len(hv)):
            if b in sh:
                conf_highs.append(sh[b])
            if b in sl:
                conf_lows.append(sl[b])
            i = int(idx[b])
            if i < i_lo or i >= i_hi or len(conf_highs) < 2 or len(conf_lows) < 2:
                continue
            # candidate PH: the most recent confirmed swing high that tops its lookback, with
            # at least one confirmed lower high after it
            for p in range(len(conf_highs) - 2, -1, -1):
                ph = conf_highs[p]
                if ph < PH_LOOKBACK or hv[ph] < hv[ph - PH_LOOKBACK:ph].max():
                    continue
                break
            else:
                continue
            if ph in used or b - ph > MAX_LEN or b - ph < MIN_LEN:
                continue
            if hv[ph + 1:b + 1].max() > hv[ph]:
                continue                            # a new high after PH: not a pullback any more
            later_highs = [q for q in conf_highs if q >= ph]
            later_lows = [q for q in conf_lows if q > ph]
            if len(later_highs) < 2 or len(later_lows) < 2:
                continue
            dh1, dh2 = hv[later_highs[-2]], hv[later_highs[-1]]
            dl1, dl2 = lv[later_lows[-2]], lv[later_lows[-1]]
            if not (dh1 > dh2 and dl1 > dl2 and cv[b] > dh2 and (b == 0 or cv[b - 1] <= dh2)):
                continue
            pl = float(lv[ph:b + 1].min())
            depth = (hv[ph] - pl) / hv[ph]
            if not (MIN_DEPTH <= depth <= MAX_DEPTH):
                continue
            k = int(np.searchsorted(conf, i, side="right")) - 1       # weekly state known before today
            while k >= 0 and conf[k] >= i:
                k -= 1
            if k < 0 or not up[k] or not np.isfinite(wl[k]) or pl <= wl[k]:
                continue
            if e not in panel.universe_on(s[i]):
                continue
            used.add(ph)
            sigs.append({"entity": e, "sig_idx": i, "ph_idx": int(idx[ph]), "ph": float(hv[ph]), "pl": pl,
                         "pl_idx": int(idx[ph + int(np.argmin(lv[ph:b + 1]))]), "dh2": float(dh2), "wl": float(wl[k]),
                         "lh_idx": [int(idx[q]) for q in later_highs[-2:]], "ll_idx": [int(idx[q]) for q in later_lows[-2:]],
                         "depth": float(depth), "stop": pl * (1 - STOP_BUF)})
    return sigs
