"""Draws N random detected weekly-uptrend pullback flips (backtesting/pullback_flip.py) for IA's
visual check: weekly panel on top, daily panel below. Writes one PDF.
    python tools/pullback_flip_charts.py OUT.pdf [N] [SEED]"""
import sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from backtesting.pullback_flip import find_pullback_flips
from tests.run_ethical_filter_history import load

out, N, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20, int(sys.argv[3]) if len(sys.argv) > 3 else 7
panel = load("ALL", None)
s = panel.sessions
O, H, L, C = (np.asarray(x, float) for x in (panel.open, panel.high, panel.low, panel.close))
col = {e: j for j, e in enumerate(panel.high.columns)}
uni = pd.read_parquet("data/pit_v2/universe_monthly.parquet"); uni["month_end"] = pd.to_datetime(uni["month_end"])
px = pd.read_parquet("data/pit_v2/prices_adjusted.parquet", columns=["entity_id", "current_symbol"]).drop_duplicates("entity_id")
sym = dict(zip(px.entity_id, px.current_symbol))
sigs = find_pullback_flips(panel, "2015-01-01", "2026-08-31")
print("signals", len(sigs))

def rank_of(e, d):
    u = uni[(uni.entity_id == e) & (uni.month_end <= d)]
    return int(u.iloc[-1]["rank"]) if len(u) else 999

pool = [x for x in sigs if rank_of(x["entity"], s[x["sig_idx"]]) <= 200]
rng = np.random.default_rng(seed)
pick = sorted(rng.choice(len(pool), size=min(N, len(pool)), replace=False), key=lambda q: pool[q]["sig_idx"])

def candles(ax, o, h, l, c):
    for x in range(len(o)):
        if not np.isfinite(o[x]): continue
        colr = "#1D9E75" if c[x] >= o[x] else "#E24B4A"
        ax.vlines(x, l[x], h[x], color=colr, lw=0.8)
        ax.add_patch(Rectangle((x - 0.32, min(o[x], c[x])), 0.64, max(abs(c[x] - o[x]), 1e-9), color=colr))

with PdfPages(out) as pdf:
    for n_, q in enumerate(pick, 1):
        sg = pool[q]; e = sg["entity"]; j = col[e]; i = sg["sig_idx"]
        fig, (aw, ad) = plt.subplots(2, 1, figsize=(11.5, 9), dpi=100, gridspec_kw={"height_ratios": [1, 1.25]})
        # weekly panel
        per = s.to_period("W-SUN")
        wk = pd.DataFrame({"o": O[:, j], "h": H[:, j], "l": L[:, j], "c": C[:, j]}, index=s)
        g = wk.groupby(per)
        W = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})
        wi = list(W.index).index(per[i])
        a, b = max(0, wi - 70), min(len(W), wi + 10)
        Ws = W.iloc[a:b]
        candles(aw, Ws.o.to_numpy(), Ws.h.to_numpy(), Ws.l.to_numpy(), Ws.c.to_numpy())
        aw.axhline(sg["wl"], color="#534AB7", ls="--", lw=1); aw.text(0, sg["wl"], " last weekly swing low", color="#534AB7", va="bottom", fontsize=8)
        aw.axhline(sg["pl"], color="#854F0B", ls=":", lw=1); aw.text(0, sg["pl"], " pullback low (new weekly higher low?)", color="#854F0B", va="top", fontsize=8)
        aw.axvspan(list(W.index).index(per[sg["ph_idx"]]) - a - 0.5, wi - a + 0.5, color="#FAC775", alpha=0.25)
        aw.axvline(wi - a, color="#3B6D11", lw=0.8)
        wt = list(range(0, len(Ws), 10)); aw.set_xticks(wt); aw.set_xticklabels([str(Ws.index[t].start_time.date()) for t in wt], fontsize=7)
        aw.set_title(f"#{n_}  {sym.get(e, e)}  —  flip on {s[i].date()}   |   WEEKLY (shaded = the pullback)", fontsize=10, loc="left")
        aw.grid(alpha=0.15)
        # daily panel
        d0, d1 = max(0, sg["ph_idx"] - 40), min(len(s) - 1, i + 30)
        rr = slice(d0, d1 + 1)
        candles(ad, O[rr, j], H[rr, j], L[rr, j], C[rr, j])
        X = lambda t: t - d0
        ad.axvspan(X(i) + 0.5, X(d1) + 0.5, color="#D3D1C7", alpha=0.25)
        ad.text(X(i) + 1, np.nanmax(H[rr, j]), "after the entry", fontsize=8, color="#5F5E5A", va="top")
        ad.annotate("pullback high", (X(sg["ph_idx"]), sg["ph"]), xytext=(-60, 12), textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
        for t in sg["lh_idx"]:
            ad.plot(X(t), H[t, j] * 1.004, "v", color="#A32D2D", ms=6)
        for t in sg["ll_idx"]:
            ad.plot(X(t), L[t, j] * 0.996, "^", color="#A32D2D", ms=6)
        ad.axhline(sg["dh2"], color="#378ADD", ls="--", lw=0.9); ad.text(X(d0), sg["dh2"], " last lower high (flip level)", color="#185FA5", va="bottom", fontsize=8)
        ad.axhline(sg["stop"], color="#A32D2D", ls=":", lw=1); ad.text(X(d0), sg["stop"], " stop (1% under pullback low)", color="#A32D2D", va="top", fontsize=8)
        ad.axhline(sg["wl"], color="#534AB7", ls="--", lw=0.8)
        ent = O[i + 1, j] if i + 1 < len(s) else np.nan
        ad.annotate("FLIP close", (X(i), C[i, j]), xytext=(-70, 30), textcoords="offset points", fontsize=8, color="#3B6D11", arrowprops=dict(arrowstyle="->", color="#3B6D11"))
        ad.plot(X(i + 1), ent, "o", color="#3B6D11", ms=6)
        risk = (ent - sg["stop"]) / ent * 100 if np.isfinite(ent) else float("nan")
        dt = list(range(0, d1 - d0 + 1, 15)); ad.set_xticks(dt); ad.set_xticklabels([str(s[d0 + t].date()) for t in dt], fontsize=7)
        ad.set_title(f"DAILY  —  red ▼▲ = the two lower highs / lower lows; green dot = entry {ent:,.1f}; pullback depth {sg['depth']*100:.1f}%; "
                     f"risk to stop {risk:.1f}%", fontsize=9, loc="left")
        ad.grid(alpha=0.15)
        fig.tight_layout(); pdf.savefig(fig); plt.close(fig)
        print(n_, sym.get(e, e), s[i].date())
