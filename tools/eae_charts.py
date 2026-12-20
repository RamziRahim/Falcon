"""Draw Entry-at-Exit levels and entries for one stock and date windows (calibration charts)."""
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from backtesting.entry_at_exit import detect

def candles(ax, d, o, h, l, c):
    for i in range(len(d)):
        col = "#2e7d32" if c[i] >= o[i] else "#222222"
        ax.vlines(i, l[i], h[i], color=col, lw=0.6)
        ax.add_patch(plt.Rectangle((i - 0.3, min(o[i], c[i])), 0.6, max(abs(c[i] - o[i]), 1e-6), color=col))

def draw(ax, df, a, b, title):
    o, h, l, c = (df[x].to_numpy(float) for x in ("Open", "High", "Low", "Close"))
    dates = df["Date"].to_numpy()
    w = np.flatnonzero((dates >= np.datetime64(a)) & (dates <= np.datetime64(b)))
    s, e = w[0], w[-1]
    candles(ax, dates[s:e + 1], o[s:e + 1], h[s:e + 1], l[s:e + 1], c[s:e + 1])
    for kind, colr in (("Z", "#66bb6a"), ("R", "#ab47bc"), ("T", "#1e88e5")):
        sig, lv = detect(o, h, l, c, kind)
        if kind in ("Z", "R"):
            for z in lv:
                if not z["flipped"]:
                    continue
                x0, x1 = max(z["born"], s), min(z.get("end", z["last"]) if False else z["last"] + 15, e)
                if x1 > s and x0 < e:
                    ax.add_patch(plt.Rectangle((x0 - s, z["bot"]), x1 - x0, z["top"] - z["bot"], color=colr, alpha=0.25))
        else:
            for ln in lv:
                x1 = min(ln["end"] if ln["end"] is not None else e, e)
                xa, xm = max(ln["j1"], s), max(ln["made"], s)
                if x1 > s and xa < e and ln["made"] <= e:
                    if xm > xa:                       # before the line was known: dotted
                        xs = np.array([xa, min(xm, x1)]); ax.plot(xs - s, ln["a"] + ln["b"] * xs, color=colr, lw=0.8, ls=":")
                    if x1 > xm:
                        xs = np.array([xm, x1]); ax.plot(xs - s, ln["a"] + ln["b"] * xs, color=colr, lw=1.4)
        for g in sig:
            if s <= g["idx"] <= e:
                ax.plot(g["idx"] - s, g["px"], marker="^", color=colr, ms=9, mec="k")
                ax.annotate(f'{g["kind"]}{g["touch"]}', (g["idx"] - s, g["px"]), xytext=(0, -16),
                            textcoords="offset points", ha="center", fontsize=7, color=colr)
    ticks = np.linspace(0, e - s, 8).astype(int)
    ax.set_xticks(ticks); ax.set_xticklabels([str(dates[s + t])[:10] for t in ticks], fontsize=7)
    ax.set_title(title, fontsize=9)

if __name__ == "__main__":
    df = pd.read_parquet(sys.argv[1]).sort_values("Date").reset_index(drop=True)
    wins = [("2022-07-01", "2023-06-30", "M&M 2022-23 (Sasi: green zone 1215-1235, rising line over highs)"),
            ("2021-01-01", "2022-03-31", "M&M 2021-22 (Sasi: green zone 735-755)"),
            ("2024-04-01", "2024-10-01", "M&M 2024 (Sasi: buy prior low ~2620 / falling line; target 2915-2975)")]
    with PdfPages(sys.argv[2]) as pdf:
        for a, b, t in wins:
            fig, ax = plt.subplots(figsize=(14, 6)); draw(ax, df, a, b, t)
            ax.text(0.01, 0.97, "green = support zone (Z)   purple = old resistance (R)   blue = trendline (T, dotted before it was known)   ^ = entry, number = touch",
                    transform=ax.transAxes, fontsize=8, va="top")
            fig.tight_layout(); pdf.savefig(fig); fig.savefig(f"/tmp/eae_{a[:4]}.png", dpi=90); plt.close(fig)
