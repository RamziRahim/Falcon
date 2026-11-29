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

## Results (2026-11-29, run as frozen)

All 441 reference checks reproduced, 0 mismatches: A10 against `buystop_mix_result.txt`, and all 48 Q0 variants against the earlier weekly and daily flip result files, in every window and sample. Full output: `data/flip_quality_rules_result.txt`.

**Verdict: 0 of 16 primaries pass.** The primary variants fail the bar.
- **The all-three-rules (`QA`) LL primaries fail mainly on half B in 2019–26.** Their half-B CAGR there is 1.0–4.0%, against the Nifty's 10.03%.
- **Most also fall below their Q0 counterpart.** For example, `FQ_W_QA_FM_b2_LL` makes 10.7 / 7.7 against Q0 13.8 / 20.2 (W2 / W1).

**Each rule's average effect against Q0**, across all 48 of that rule's variants (pp of CAGR):

| | ALL W2 | ALL W1 | B W2 | B W1 | H0 | Avg risk W1 (Q0) |
|---|---|---|---|---|---|---|
| Weekly QD (real downtrend) | +0.0 | +1.8 | +0.0 | +0.5 | −0.4 | 14.9% (14.4) |
| Weekly QF (fresh flip) | +1.1 | +1.0 | −1.1 | −2.3 | −5.5 | 14.0% (14.4) |
| Weekly QX (not extended) | −1.4 | −1.5 | −3.6 | −5.8 | −5.0 | 12.8% (14.4) |
| Weekly QA (all three) | −2.4 | −3.7 | −3.3 | −9.4 | −6.7 | 13.3% (14.4) |
| Daily QD | −0.2 | +0.3 | +0.6 | +1.2 | −0.1 | 9.2% (8.9) |
| Daily QF | −0.1 | −0.4 | −0.3 | −1.9 | −1.7 | 8.7% (8.9) |
| Daily QX | −1.7 | +0.9 | −2.8 | −1.2 | +7.0 | 7.8% (8.9) |
| Daily QA | −2.6 | +0.3 | −3.9 | −2.9 | +4.9 | 8.0% (8.9) |

**Reading:**
- The "not extended" rule (QX) hurts. Setups where price ran hard after the flip are disproportionately the winners, so momentum is the edge here, not a flaw.
- The real-downtrend rule (QD) is roughly neutral to slightly positive.
- None of the rules reduces the stop distance much.

**Recorded for information only** (not judged; picked after the fact from 224 variants):
- Five non-primary weekly variants meet all four conditions numerically:

| Variant | ALL H0 / W2 / W1 | Half B W2 / W1 |
|---|---|---|
| `FQ_W_QF_N_b_LL` | 24.6 / 18.3 / 18.2 | 16.4 / 13.9 |
| `FQ_W_QD_N_b_LL` | 27.9 / 17.2 / 13.5 | 15.7 / 10.5 |
| `FQ_W_QF_FM_a_LL` | 26.0 / 13.3 / 23.7 | 10.0 / 18.2 |
| `FQ_W_QF_FM_b_LL` | 22.6 / 13.2 / 22.5 | 9.5 / 17.4 |
| `FQ_W_QD_FM_b_LL` | 28.5 / 12.1 / 20.5 | 9.5 / 18.2 |

- They were not primaries, and choosing the best of many variants after the fact overstates them. Adopting any of them would need its own frozen confirmation test.
