# Flip quality rules (real downtrend, fresh flip, not extended) — pre-registration

**Status: FROZEN on 2026-11-29 14:52 IST** (by IA, numbers as proposed)

## Question

IA (2026-11-29) looked at five real daily setups (`/mnt/user-data/outputs/flip_charts/`) and found that only one matched the intended pattern.

The coded rules allow three things the pattern should not:
- a "downtrend" whose lower high or lower low is only 0.2–0.6% lower than the one before;
- a first higher low that forms weeks after the flip;
- a first higher low that forms after a large run.

Across all daily setups, price had already risen a median 30% from the downtrend's last low to the breakout level (weekly: 59%).

IA: "Try all". The three rules below are tested alone and together.

## The three rules

Everything not listed here is as frozen in:
- `docs/structure_flip_preregistration.md`
- `docs/weekly_flip_exits_preregistration.md`
- `docs/weekly_flip_trend_filter_preregistration.md`
- `docs/daily_flip_weekly_trend_preregistration.md`

In particular, swings are k = 2 weekly and k = 3 daily, and daily uses the calendar-time version C.

Notation:
- H1 > H2 are the downtrend's last two swing highs, and L1 > L2 its last two swing lows.
- The break is the close above H2.
- HL1 is the first higher low after the break.
- HH is the highest high from the break to HL1's confirmation.

The numbers are Claude's proposals; IA gave none. They are fixed before the run.

| Rule | Code | Condition | Daily | Weekly |
|---|---|---|---|---|
| **Real downtrend** | `QD` | The fall from H1 to the lowest low before the break is at least D, **and** H2 ≤ H1 × (1 − s) **and** L2 ≤ L1 × (1 − s) | D = 8%, s = 1% | D = 15%, s = 2% |
| **Fresh flip** | `QF` | HL1 is confirmed within N bars of the break bar | N = 15 sessions | N = 8 weeks |
| **Not extended** | `QX` | HH ≤ H2 × (1 + X), so price has not run more than X above the break level before HL1 | X = 10% | X = 20% |
| **All three** | `QA` | `QD` and `QF` and `QX` | | |
| **None** (reference) | `Q0` | The rules as frozen before | | |

**Applying the rules:**
- `QD` decides whether a break counts as a flip.
- When a `QF` or `QX` condition fails, that setup is abandoned, and detection carries on as before.
- For second-flip entries (a2 / b2), the rules apply to the first flip, the one HL2 builds on. The second-flip steps are unchanged.

## Variants: 240

Names follow the pattern `FQ_<W|D>_<Q0|QD|QF|QX|QA>_<N|FM>_<a|b|a2|b2>_<LL|STR|R3>`.

- **Timeframes:** W, D.
- **Rule sets:** Q0, QD, QF, QX, QA.
- **Filters:**
  - N = no filter;
  - FM = trend filter. On weekly flips, the monthly close must be above a rising 10-month average. On daily flips, the weekly close must be above a rising 10-week average.
- **Entries:** a, b, a2, b2.
- **Exits:** LL, STR, R3 (as frozen). Each variant runs without a holding window.

**Count:** 2 × 5 × 2 × 4 × 3 = 240.

## Reference checks

The run stops on any mismatch beyond 0.05pp.
- A10 must reproduce `data/buystop_mix_result.txt`.
- Q0 variants must reproduce the earlier result files:

| Q0 variant | Must reproduce | In |
|---|---|---|
| Weekly `Q0_N` | `WF_<entry>_<exit>` | `data/weekly_flip_exits_result.txt` |
| Weekly `Q0_FM` | `TF_FM_<entry>_<exit>` | `data/weekly_flip_trend_filter_result.txt` |
| Daily `Q0_N` | `DU_<entry>_<exit>_C` | `data/daily_flip_weekly_trend_result.txt` |
| Daily `Q0_FM` | `DF_FM_<entry>_<exit>_C` | `data/daily_flip_weekly_trend_result.txt` |

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter.
- **Reported for every variant:**
  - CAGR, max DD, trades and win rate;
  - the exit mix;
  - average risk to the stop and the risk bands;
  - signals kept by each rule;
  - the median run from L2 to HH;
  - year by year (all stocks).

## Adoption bar

**Judged: 16 primaries,** the `QA` variants with the LL exit, for each:
- timeframe (W, D),
- filter (N, FM),
- entry (a, b, a2, b2).

Each primary must pass all four conditions:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's.
2. **Half B, W1 and W2:** CAGR above the Nifty's.
3. **H0 2001–06, all stocks:** CAGR above the Nifty's.
4. **All stocks, W1 and W2:** CAGR at least that of the same timeframe, filter, entry and exit under Q0.

The verdict states how many of the 16 pass. The other 224 variants are reported only.

A pass means "candidate for paper trading"; IA decides. No re-tuning, no extra variants.

## Output

- `data/flip_quality_rules_result.txt`
- **Code:** optional `find_signals` parameters in `backtesting/structure_flip.py`, with defaults unchanged:
  - `min_fall`
  - `min_step`
  - `max_flip_bars`
  - `max_ext`
- **Runner:** `tests/run_flip_quality_rules.py`
- A dated Results section here, and scorecard rows.
