"""
Falcon -- higher-low entries (a / a2) with a breakout checkpoint (stop to cost, or take profit at the
breakout) and a fixed window (daily 10 sessions, weekly 42), two stops (HS / DS), per
docs/higher_low_breakout_checkpoint_preregistration.md. Data: data/pit_v2, no ethical filter.

    PYTHONHASHSEED=0 python tests/run_higher_low_breakout_checkpoint.py > data/higher_low_breakout_checkpoint.log
"""
import sys
sys.path.insert(0, ".")

import gc
import os

import pandas as pd

from backtesting.pit_strategies import _cagr, equal_weight_universe, run_momentum
from backtesting.structure_flip import filter_signals, find_signals, monthly_uptrend, run_flip, swing_lows, weekly_uptrend
from tests.half_a import report
from tests.run_daily_flip_weekly_trend import check
from tests.run_ethical_filter_history import load

PREREG = "docs/higher_low_breakout_checkpoint_preregistration.md"
WINDOWS = {"H0": ("2001-01-01", "2006-12-31"), "W2": ("2008-01-01", "2017-12-31"), "W1": ("2019-01-01", "2026-10-30")}
EXITS = ("STR", "R2", "R3", "LL", "H2", "H3", "WIN")
RULES = [f"BE_{x}" for x in EXITS] + ["TP"] + [f"PL_{x}" for x in EXITS]
HOLD = {"W": 42, "D": 10}
CODES = [f"HB_{tf}_{sk}_{fl}_{en}_{r}" for tf in ("W", "D") for sk in ("HS", "DS") for fl in ("N", "FM")
         for en in ("a", "a2") for r in RULES]
PRIMARIES = tuple(f"HB_{tf}_{sk}_{fl}_{en}_{r}" for tf in ("W", "D") for sk in ("HS", "DS") for fl in ("N", "FM")
                  for en in ("a", "a2") for r in ("BE_LL", "TP"))
WREFS = ("WF_a_LL", "WF_a2_LL")


def main():
    if "**Status: FROZEN" not in open(PREREG, encoding="utf-8").read():
        raise SystemExit(f"{PREREG} is not frozen.")
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("Run with PYTHONHASHSEED=0.")
    ix = pd.read_parquet("data/pit_sources/indices_2000_2026.parquet")
    ix["Date"] = pd.to_datetime(ix["Date"])
    nifty = ix[ix["Index"] == "NIFTY 50"].set_index("Date")["Close"].sort_index()
    out = open("data/higher_low_breakout_checkpoint_result.txt", "w", encoding="utf-8")
    out.write("Benchmark: NSE NIFTY 50. Data data/pit_v2, no ethical filter. Blocks are CODE@SAMPLE.\n")
    res, nifty_cagr, yearly, extra = {}, {}, {}, {}
    for sample in ("ALL", "A", "B"):
        panel = load(sample, None)
        sig, lows = {}, {}
        sig[("W", "a")], sig[("W", "a2")] = find_signals(panel, "W"), find_signals(panel, "W", second=True)
        sig[("D", "a")] = find_signals(panel, "D", expiry=65, hl1_bars=130)
        sig[("D", "a2")] = find_signals(panel, "D", second=True, expiry=65, hl1_bars=130)
        lows["W"], lows["D"] = swing_lows(panel, "W"), swing_lows(panel, "D")
        trend = {"W": monthly_uptrend(panel, "FM"), "D": weekly_uptrend(panel, "FM")}
        fsig = {}
        for (tf, en), ss in sig.items():
            fsig[(tf, "N", en)] = ss
            fsig[(tf, "FM", en)] = filter_signals(ss, trend[tf])
            out.write(f"signals {sample} {tf} {en}: {len(ss)}, FM kept {len(fsig[(tf, 'FM', en)])}\n")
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
            for code in WREFS:
                en = code.split("_")[1]
                eq, tr = run_flip(panel, a, b, "W", "a", "LL", sig[("W", en)], lows["W"])
                check(out, "data/weekly_flip_exits_result.txt", code, code, sample, w,
                      report(out, f"{code}@{sample}", w, a, b, eq, tr, nifty, ew))
            for code in CODES:
                _, tf, sk, fl, en, *r = code.split("_")
                kind, ex = (r[0], r[1]) if len(r) == 2 else ("TP", "WIN")
                st = {}
                eq, tr = run_flip(panel, a, b, tf, "a", ex, fsig[(tf, fl, en)], lows[tf], stats=st,
                                  be_at_breakout=(kind == "BE"), tp_at_breakout=(kind == "TP"), max_hold=HOLD[tf],
                                  stop_key="hl" if sk == "HS" else "deep")
                info = {k: v for k, v in st.items() if k != "risk_sum"}
                if st.get("entries"):
                    info["avg_risk_pct"] = round(100 * st["risk_sum"] / st["entries"], 2)
                    info["bo_hit_pct"] = round(100 * st.get("bo_hits", 0) / st["entries"], 1)
                if not tr.empty and {"entry_date", "exit_date"} <= set(tr.columns):
                    ss_ = panel.sessions
                    info["avg_hold_sessions"] = round(float((ss_.searchsorted(pd.to_datetime(tr["exit_date"]))
                                                            - ss_.searchsorted(pd.to_datetime(tr["entry_date"]))).mean()), 1)
                res[(sample, w, code)] = report(out, f"{code}@{sample}", w, a, b, eq, tr, nifty, ew, info)
                if sample == "ALL":
                    e_ = eq["equity"]
                    ye = e_.groupby(e_.index.year).last()
                    yearly[(code, w)] = (ye / pd.concat([pd.Series([e_.iloc[0]], index=[ye.index[0] - 1]), ye]).shift(1).dropna() - 1) * 100
            out.flush()
            print(sample, w, {c: res[(sample, w, c)]["cagr_pct"] for c in ("A10",) + PRIMARIES[:8]}, flush=True)
        del panel, sig, lows, fsig
        gc.collect()
    out.write(f"\n{'=' * 70}\nSUMMARY: CAGR % (max DD %, checks /6). Nifty 50 CAGR: {nifty_cagr}\n{'=' * 70}\n")
    for sample in ("ALL", "A", "B"):
        for code in ["A10"] + CODES:
            parts = [f"{w} {res[(sample, w, code)]['cagr_pct']:.2f} ({res[(sample, w, code)]['max_drawdown_pct']:.1f}, "
                     f"{sum(res[(sample, w, code)]['checks'].values())}/6)" for w in WINDOWS]
            out.write(f"  {code + '@' + sample:30s} " + " | ".join(parts) + "\n")
    out.write("\nYEAR BY YEAR, all stocks, % return per calendar year (part years at window edges)\n")
    years = sorted({y for (c, w), s in yearly.items() for y in s.index})
    out.write(f"  {'code':26s} " + " ".join(f"{y:>6d}" for y in years) + "\n")
    for code in CODES:
        vals = {y: v for w in WINDOWS for y, v in yearly[(code, w)].items()}
        out.write(f"  {code:26s} " + " ".join(f"{vals[y]:6.1f}" if y in vals else "     -" for y in years) + "\n")
    g = lambda s, w, c: float(res[(s, w, c)]["cagr_pct"])
    out.write("\nVERDICT (each primary: ALL W1 & W2 CAGR >= Nifty + 3.0pp; half B W1 & W2 CAGR > Nifty; ALL H0 CAGR > Nifty; "
              "ALL W1 & W2 CAGR >= plain counterpart (BE_LL vs PL_LL, TP vs PL_WIN)):\n")
    passed = 0
    for code in PRIMARIES:
        conds = [(f"ALL {w} {g('ALL', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f} + 3", g("ALL", w, code) >= nifty_cagr[w] + 3.0)
                 for w in ("W2", "W1")]
        conds += [(f"B {w} {g('B', w, code):.2f} vs Nifty {nifty_cagr[w]:.2f}", g("B", w, code) > nifty_cagr[w]) for w in ("W2", "W1")]
        conds.append((f"ALL H0 {g('ALL', 'H0', code):.2f} vs Nifty {nifty_cagr['H0']:.2f}", g("ALL", "H0", code) > nifty_cagr["H0"]))
        base = code.replace("BE_LL", "PL_LL") if code.endswith("BE_LL") else code[:-2] + "PL_WIN"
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
