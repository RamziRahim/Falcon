"""
Falcon -- flip quality rules (real downtrend QD, fresh flip QF, not extended QX, all QA; Q0 = as
before) on weekly and daily flips, per docs/flip_quality_rules_preregistration.md.
Data: data/pit_v2, no ethical filter.

    PYTHONHASHSEED=0 python tests/run_flip_quality_rules.py > data/flip_quality_rules.log
"""
import sys
sys.path.insert(0, ".")

import gc
import os

import numpy as np
import pandas as pd

from backtesting.pit_strategies import _cagr, equal_weight_universe, run_momentum
from backtesting.structure_flip import filter_signals, find_signals, monthly_uptrend, run_flip, swing_lows, weekly_uptrend
from tests.half_a import report
from tests.run_daily_flip_weekly_trend import check
from tests.run_ethical_filter_history import load

PREREG = "docs/flip_quality_rules_preregistration.md"
WINDOWS = {"H0": ("2001-01-01", "2006-12-31"), "W2": ("2008-01-01", "2017-12-31"), "W1": ("2019-01-01", "2026-10-30")}
ENTRIES = {"a": ("first", "a"), "b": ("first", "b"), "a2": ("second", "a"), "b2": ("second", "b")}
EXITS = ("LL", "STR", "R3")
RULES = ("Q0", "QD", "QF", "QX", "QA")
PARAMS = {
    "D": {"QD": dict(min_fall=0.08, min_step=0.01), "QF": dict(max_flip_bars=15), "QX": dict(max_ext=0.10)},
    "W": {"QD": dict(min_fall=0.15, min_step=0.02), "QF": dict(max_flip_bars=8), "QX": dict(max_ext=0.20)},
}
for _tf in PARAMS:
    PARAMS[_tf]["QA"] = {**PARAMS[_tf]["QD"], **PARAMS[_tf]["QF"], **PARAMS[_tf]["QX"]}
    PARAMS[_tf]["Q0"] = {}
BASE = {"D": dict(expiry=65, hl1_bars=130), "W": {}}
CODES = [f"FQ_{tf}_{q}_{fl}_{en}_{ex}" for tf in ("W", "D") for q in RULES for fl in ("N", "FM") for en in ENTRIES for ex in EXITS]
PRIMARIES = tuple(f"FQ_{tf}_QA_{fl}_{en}_LL" for tf in ("W", "D") for fl in ("N", "FM") for en in ENTRIES)


def ref_of(tf, fl, en, ex):
    if tf == "W":
        return ("data/weekly_flip_exits_result.txt", f"WF_{en}_{ex}") if fl == "N" else \
               ("data/weekly_flip_trend_filter_result.txt", f"TF_FM_{en}_{ex}")
    return ("data/daily_flip_weekly_trend_result.txt", f"DU_{en}_{ex}_C" if fl == "N" else f"DF_FM_{en}_{ex}_C")


def main():
    if "**Status: FROZEN" not in open(PREREG, encoding="utf-8").read():
        raise SystemExit(f"{PREREG} is not frozen.")
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("Run with PYTHONHASHSEED=0.")
    ix = pd.read_parquet("data/pit_sources/indices_2000_2026.parquet")
    ix["Date"] = pd.to_datetime(ix["Date"])
    nifty = ix[ix["Index"] == "NIFTY 50"].set_index("Date")["Close"].sort_index()
    out = open("data/flip_quality_rules_result.txt", "w", encoding="utf-8")
    out.write("Benchmark: NSE NIFTY 50. Data data/pit_v2, no ethical filter. Blocks are CODE@SAMPLE.\n")
    res, nifty_cagr, yearly, risk = {}, {}, {}, {}
    for sample in ("ALL", "A", "B"):
        panel = load(sample, None)
        lows = {"W": swing_lows(panel, "W"), "D": swing_lows(panel, "D")}
        trend = {"W": monthly_uptrend(panel, "FM"), "D": weekly_uptrend(panel, "FM")}
        sig = {}
        for tf in ("W", "D"):
            for q in RULES:
                kw = {**BASE[tf], **PARAMS[tf][q]}
                for which in ("first", "second"):
                    ss = find_signals(panel, tf, second=(which == "second"), **kw)
                    sig[(tf, q, "N", which)] = ss
                    sig[(tf, q, "FM", which)] = filter_signals(ss, trend[tf])
                    for fl in ("N", "FM"):
                        s2 = [x for x in sig[(tf, q, fl, which)] if x["deep"] > 0]
                        run = np.median([x["hh"] / x["deep"] - 1 for x in s2]) * 100 if s2 else float("nan")
                        rk = np.median([x["hh"] / x["hl"] - 1 for x in s2]) * 100 if s2 else float("nan")
                        out.write(f"signals {sample} {tf} {q} {fl} {which}: {len(sig[(tf, q, fl, which)])} | median run L2->HH {run:.1f}% | "
                                  f"median HH above HL {rk:.1f}%\n")
            print(sample, tf, {q: len(sig[(tf, q, 'N', 'first')]) for q in RULES}, flush=True)
        del trend
        for w, (a, b) in WINDOWS.items():
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            ew = equal_weight_universe(panel, a, b)
            am = run_momentum(panel, a, b, stop_pct=0.10)
            res[(sample, w, "A10")] = report(out, f"A10@{sample}", w, a, b, am[0], am[1], nifty, ew)
            check(out, "data/buystop_mix_result.txt", "A10", "A10", sample, w, res[(sample, w, "A10")])
            days = am[0].index
            nf = nifty.reindex(nifty.index.union(days)).ffill().reindex(days)
            nifty_cagr[w] = round(_cagr(nf), 2)
            for code in CODES:
                _, tf, q, fl, en, ex = code.split("_")
                which, mode = ENTRIES[en]
                st = {}
                eq, tr = run_flip(panel, a, b, tf, mode, ex, sig[(tf, q, fl, which)], lows[tf], stats=st)
                info = {k: v for k, v in st.items() if k != "risk_sum"}
                if st.get("entries"):
                    info["avg_risk_pct"] = round(100 * st["risk_sum"] / st["entries"], 2)
                if not tr.empty:
                    info["exits"] = tr["exit_reason"].value_counts().to_dict()
                res[(sample, w, code)] = report(out, f"{code}@{sample}", w, a, b, eq, tr, nifty, ew, info)
                if q == "Q0":
                    f, c = ref_of(tf, fl, en, ex)
                    check(out, f, c, code, sample, w, res[(sample, w, code)])
                if sample == "ALL":
                    e_ = eq["equity"]
                    ye = e_.groupby(e_.index.year).last()
                    yearly[(code, w)] = (ye / pd.concat([pd.Series([e_.iloc[0]], index=[ye.index[0] - 1]), ye]).shift(1).dropna() - 1) * 100
                    n = st.get("entries", 0) or 1
                    risk[(code, w)] = (round(100 * st.get("risk_sum", 0) / n, 1),) + tuple(
                        round(100 * st.get(kk, 0) / n) for kk in ("risk_lt5", "risk_5to10", "risk_ge10"))
            out.flush()
            print(sample, w, {c: res[(sample, w, c)]["cagr_pct"] for c in ("A10",) + PRIMARIES}, flush=True)
        del panel, sig, lows
        gc.collect()
    out.write(f"\n{'=' * 70}\nSUMMARY: CAGR % (max DD %, checks /6). Nifty 50 CAGR: {nifty_cagr}\n{'=' * 70}\n")
    for sample in ("ALL", "A", "B"):
        for code in ["A10"] + CODES:
            parts = [f"{w} {res[(sample, w, code)]['cagr_pct']:.2f} ({res[(sample, w, code)]['max_drawdown_pct']:.1f}, "
                     f"{sum(res[(sample, w, code)]['checks'].values())}/6)" for w in WINDOWS]
            out.write(f"  {code + '@' + sample:28s} " + " | ".join(parts) + "\n")
    out.write("\nRISK TO THE STOP (all stocks): average % | share <5% / 5-10% / >=10%\n")
    for code in CODES:
        out.write(f"  {code:24s} " + " | ".join(f"{w} {risk[(code, w)][0]}% ({risk[(code, w)][1]}/{risk[(code, w)][2]}/{risk[(code, w)][3]})"
                                            for w in WINDOWS) + "\n")
    out.write("\nYEAR BY YEAR, all stocks, % return per calendar year (part years at window edges)\n")
    years = sorted({y for (c, w), s in yearly.items() for y in s.index})
    out.write(f"  {'code':24s} " + " ".join(f"{y:>6d}" for y in years) + "\n")
    for code in CODES:
        vals = {y: v for w in WINDOWS for y, v in yearly[(code, w)].items()}
        out.write(f"  {code:24s} " + " ".join(f"{vals[y]:6.1f}" if y in vals else "     -" for y in years) + "\n")
    g = lambda s, w, c: float(res[(s, w, c)]["cagr_pct"])
    out.write("\nVERDICT (each primary: ALL W1 & W2 CAGR >= Nifty + 3.0pp; half B W1 & W2 CAGR > Nifty; ALL H0 CAGR > Nifty; "
              "ALL W1 & W2 CAGR >= the same variant under Q0):\n")
    passed = 0
    for code in PRIMARIES:
        conds = [(f"ALL {w} {g('ALL', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f} + 3", g("ALL", w, code) >= nifty_cagr[w] + 3.0)
                 for w in ("W2", "W1")]
        conds += [(f"B {w} {g('B', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f}", g("B", w, code) > nifty_cagr[w]) for w in ("W2", "W1")]
        conds.append((f"ALL H0 {g('ALL', 'H0', code):.2f} vs Nifty {nifty_cagr['H0']:.2f}", g("ALL", "H0", code) > nifty_cagr["H0"]))
        base = code.replace("_QA_", "_Q0_")
        conds += [(f"ALL {w} {g('ALL', w, code):.2f} vs {base} {g('ALL', w, base):.2f}", g("ALL", w, code) >= g("ALL", w, base))
                  for w in ("W2", "W1")]
        ok = all(x for _, x in conds)
        passed += ok
        out.write(f"  {code}: " + "; ".join(f"{t} {'PASS' if x else 'FAIL'}" for t, x in conds) + f" => {'PASSES' if ok else 'FAILS'}\n")
    out.write(f"  => {passed} of {len(PRIMARIES)} primaries passed (IA decides)\n")
    out.close()
    print("ALLDONE")


if __name__ == "__main__":
    main()
