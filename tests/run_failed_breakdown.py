"""
Falcon -- failed breakdown of a support zone (sweep and reclaim), per docs/failed_breakdown_preregistration.md.
Data: data/pit_v2, no ethical filter.

    PYTHONHASHSEED=0 python tests/run_failed_breakdown.py > data/failed_breakdown.log
"""
import sys
sys.path.insert(0, ".")

import gc
import os

import pandas as pd

from backtesting.entry_at_exit import build as build_eae, run_eae
from backtesting.failed_breakdown import build
from backtesting.pit_strategies import _cagr, equal_weight_universe, run_momentum
from backtesting.structure_flip import monthly_uptrend
from tests.half_a import report
from tests.run_daily_flip_weekly_trend import check
from tests.run_ethical_filter_history import load

PREREG = "docs/failed_breakdown_preregistration.md"
WINDOWS = {"H0": ("2001-01-01", "2006-12-31"), "W2": ("2008-01-01", "2017-12-31"), "W1": ("2019-01-01", "2026-10-30")}
CODES = [f"FBD_{k}_W{w}_{r}" for k in ("Z", "R") for w in (5, 10) for r in ("R2", "R3")]
PRIMARIES = ("FBD_Z_W10_R2", "FBD_Z_W10_R3")


def main():
    if "**Status: FROZEN" not in open(PREREG, encoding="utf-8").read():
        raise SystemExit(f"{PREREG} is not frozen.")
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("Run with PYTHONHASHSEED=0.")
    ix = pd.read_parquet("data/pit_sources/indices_2000_2026.parquet")
    ix["Date"] = pd.to_datetime(ix["Date"])
    nifty = ix[ix["Index"] == "NIFTY 50"].set_index("Date")["Close"].sort_index()
    out = open("data/failed_breakdown_result.txt", "w", encoding="utf-8")
    out.write("Benchmark: NSE NIFTY 50. Data data/pit_v2, no ethical filter. Blocks are CODE@SAMPLE.\n")
    res, nifty_cagr, yearly, extra = {}, {}, {}, {}
    for sample in ("ALL", "A", "B"):
        panel = load(sample, None)
        trend = monthly_uptrend(panel, "FM")
        setups = build(panel)
        eae = build_eae(panel, kinds=("Z",))["Z"]
        out.write(f"setups {sample}: " + ", ".join(f"{k} {len(v)}" for k, v in setups.items()) + "\n")
        print(sample, {k: len(v) for k, v in setups.items()}, flush=True)
        for w, (a, b) in WINDOWS.items():
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            ew = equal_weight_universe(panel, a, b)
            am = run_momentum(panel, a, b, stop_pct=0.10)
            res[(sample, w, "A10")] = report(out, f"A10@{sample}", w, a, b, am[0], am[1], nifty, ew)
            check(out, "data/buystop_mix_result.txt", "A10", "A10", sample, w, res[(sample, w, "A10")])
            eq0, tr0 = run_eae(panel, a, b, eae, 0.0, "TGT", 4, trend)
            r0 = report(out, f"EAE_Z_B0_TGT_L4@{sample}", w, a, b, eq0, tr0, nifty, ew)
            check(out, "data/entry_at_exit_result.txt", "EAE_Z_B0_TGT_L4", "EAE_Z_B0_TGT_L4", sample, w, r0)
            days = am[0].index
            nf = nifty.reindex(nifty.index.union(days)).ffill().reindex(days)
            nifty_cagr[w] = round(_cagr(nf), 2)
            for code in CODES:
                _, k, ww, rr = code.split("_")
                st = {}
                su = setups[(k, int(ww[1:]))]
                eq, tr = run_eae(panel, a, b, su, None, rr, None, trend, stats=st)
                n = st.get("entries", 0)
                info = {"signals": st.get("signals", 0), "entries": n, "slot_full_skips": st.get("slot_full_skips", 0)}
                if n:
                    info["avg_risk_pct"] = round(100 * st["risk_sum"] / n, 2)
                    if sample == "ALL" and w == "W1":
                        dd = [x["depth"] for x in su]
                        info["median_sweep_depth_pct_all_setups"] = round(100 * float(pd.Series(dd).median()), 2) if dd else None
                    if st.get("closed"):
                        info["avg_hold_sessions"] = round(st["hold_sum"] / st["closed"], 1)
                if not tr.empty:
                    vc = tr["exit_reason"].value_counts().to_dict()
                    info["exits"] = vc
                    info["target_hit_pct"] = round(100 * vc.get("TARGET", 0) / len(tr), 1)
                    cl = tr[tr["exit_reason"] != "OPEN_AT_END"]
                    if len(cl):
                        info["win_pct"] = round(100 * float((cl["pnl"] > 0).mean()), 1)
                res[(sample, w, code)] = report(out, f"{code}@{sample}", w, a, b, eq, tr, nifty, ew, info)
                if sample == "ALL":
                    extra[(code, w)] = info
                    e_ = eq["equity"]
                    ye = e_.groupby(e_.index.year).last()
                    yearly[(code, w)] = (ye / pd.concat([pd.Series([e_.iloc[0]], index=[ye.index[0] - 1]), ye]).shift(1).dropna() - 1) * 100
            out.flush()
            print(sample, w, {c: res[(sample, w, c)]["cagr_pct"] for c in ("A10",) + PRIMARIES}, flush=True)
        del panel, setups, trend, eae
        gc.collect()
    out.write(f"\n{'=' * 70}\nSUMMARY: CAGR % (max DD %, checks /6). Nifty 50 CAGR: {nifty_cagr}\n{'=' * 70}\n")
    for sample in ("ALL", "A", "B"):
        for code in ["A10"] + CODES:
            parts = [f"{w} {res[(sample, w, code)]['cagr_pct']:.2f} ({res[(sample, w, code)]['max_drawdown_pct']:.1f}, "
                     f"{sum(res[(sample, w, code)]['checks'].values())}/6)" for w in WINDOWS]
            out.write(f"  {code + '@' + sample:28s} " + " | ".join(parts) + "\n")
    out.write("\nTRADE SHAPE (all stocks): win % | target hit % | avg risk % | avg hold\n")
    for code in CODES:
        out.write(f"  {code:20s} " + " | ".join(
            f"{w} win {extra[(code, w)].get('win_pct')} "
            f"tg {extra[(code, w)].get('target_hit_pct')} rk {extra[(code, w)].get('avg_risk_pct')} hd {extra[(code, w)].get('avg_hold_sessions')}"
            for w in WINDOWS) + "\n")
    out.write("\nYEAR BY YEAR, all stocks, % return per calendar year (part years at window edges)\n")
    years = sorted({y for (c, w), s in yearly.items() for y in s.index})
    out.write(f"  {'code':20s} " + " ".join(f"{y:>6d}" for y in years) + "\n")
    for code in CODES:
        vals = {y: v for w in WINDOWS for y, v in yearly[(code, w)].items()}
        out.write(f"  {code:20s} " + " ".join(f"{vals[y]:6.1f}" if y in vals else "     -" for y in years) + "\n")
    g = lambda s, w, c: float(res[(s, w, c)]["cagr_pct"])
    out.write("\nVERDICT (each primary: ALL W1 & W2 CAGR >= Nifty + 3.0pp; half B W1 & W2 CAGR > Nifty; ALL H0 CAGR > Nifty):\n")
    passed = 0
    for code in PRIMARIES:
        conds = [(f"ALL {w} {g('ALL', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f} + 3", g("ALL", w, code) >= nifty_cagr[w] + 3.0)
                 for w in ("W2", "W1")]
        conds += [(f"B {w} {g('B', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f}", g("B", w, code) > nifty_cagr[w]) for w in ("W2", "W1")]
        conds.append((f"ALL H0 {g('ALL', 'H0', code):.2f} vs Nifty {nifty_cagr['H0']:.2f}", g("ALL", "H0", code) > nifty_cagr["H0"]))
        ok = all(x for _, x in conds)
        passed += ok
        out.write(f"  {code}: " + "; ".join(f"{t} {'PASS' if x else 'FAIL'}" for t, x in conds) + f" => {'PASSES' if ok else 'FAILS'}\n")
    out.write(f"  => {passed} of {len(PRIMARIES)} primaries passed (IA decides)\n")
    out.close()
    print("ALLDONE")


if __name__ == "__main__":
    main()
