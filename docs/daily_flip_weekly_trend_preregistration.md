# Daily structure flip inside a weekly uptrend — pre-registration

**Status: FROZEN on 2026-11-28 15:11 IST** (by IA; FR kept monthly as drafted)

## Question

IA (2026-11-28), after the weekly-flip trend-filter test (`docs/weekly_flip_trend_filter_preregistration.md`): run the same strategy one timeframe down.
- The stock must be in a **weekly** uptrend.
- Inside it, find a **daily** downtrend.
- Trade the daily flip (first or second) with the same entries and exits.

Daily flips have much nearer higher lows than weekly flips. Does this give tighter stops and still beat the Nifty?

## What changes from the weekly test

Every rule not listed here is as frozen in:
- `docs/structure_flip_preregistration.md`
- `docs/weekly_flip_exits_preregistration.md`
- `docs/weekly_flip_trend_filter_preregistration.md`

| Item | Weekly test | This test (daily) |
|---|---|---|
| Bars for the downtrend, swings, flip and higher lows | weekly | **daily sessions** |
| Swing strength | 2 bars each side | **3 sessions each side** (IA). A swing is confirmed 3 sessions after its bar. |
| Downtrend | two lower highs and two lower lows (weekly) | the same rule on daily swings |
| LL exit | a weekly close below the latest confirmed weekly swing low | **a daily close** below the latest confirmed daily swing low; sold at the next open |
| STR exit | the stop trails 1% under each higher weekly swing low | trails 1% under each higher **daily** swing low |
| Trend filter | monthly uptrend | **weekly uptrend** (below) |

The stop stays 1% below the higher low the entry was based on. Entries (a, b, a2, b2), the R2/R3/H2/H3 exits, sizing (1/20 of equity), 20 slots, the tie-break (largest prior fall first), universe, costs and data are all unchanged.

## Time limits: two versions (IA chose to test both)

| Limit | **C** = same calendar time | **B** = same bar count |
|---|---|---|
| Setup alive / buy-stop cancelled after | 65 sessions (13 weeks) | 13 sessions |
| HL1 must reach the HH2 close within | 130 sessions (26 weeks) | 26 sessions |
| T26 time exit, at the open after | 130 sessions | 26 sessions |

## Weekly-uptrend filters (IA: all three, weekly)

Each filter is evaluated at the last completed week (W-SUN bars) whose final session is on or before the session the daily setup is confirmed (`sig_idx`).

| Code | The stock's weekly trend is "up" when … |
|---|---|
| **FS** (weekly structure) | its last two confirmed weekly swing highs are rising **and** its last two confirmed weekly swing lows are rising. Weekly swings use k = 2, as in the weekly flip. |
| **FR** (momentum rank) | **unchanged from the monthly test:** top 100 of the month's point-in-time universe by A10's 12-1 score. It is evaluated at the last completed **month** on or before `sig_idx`, because the rank is a monthly A10 quantity. |
| **FM** (10-week average) | its weekly close is above the 10-week simple average of weekly closes, **and** that average is above the previous week's |

## Variants

The test has **224 variants** in total.

**Filtered: 168 variants,** named `DF_<filter>_<entry>_<exit>_<C|B>`, for example `DF_FM_b2_LL_C`:
- **Filters:** FS, FR, FM.
- **Entries:** a, b, a2, b2.
- **Exits:** STR, R2, R3, T26, LL, H2, H3.
- **Time versions:** C, B.

**Unfiltered daily flip: 56 variants,** named `DU_<entry>_<exit>_<C|B>`. These are the baseline for condition 4.

**References** (the run stops on any mismatch beyond 0.05pp):
- A10 must reproduce `data/buystop_mix_result.txt`.
- `WF_b_LL` and `WF_b2_LL` (weekly, unchanged code path) must reproduce `data/weekly_flip_exits_result.txt` in every window and sample.

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter.
- **Reported for every variant:**
  - CAGR, max DD, trades and win rate;
  - the exit mix;
  - the initial-risk distribution (< 5% / 5–10% / ≥ 10%) and the average risk;
  - year-by-year returns (all stocks);
  - signals found and signals kept by each filter.

## Adoption bar

**Judged: 12 primaries,** b and b2 with the LL exit under each filter, in both time versions:
- `DF_FS_b_LL_C`, `DF_FS_b2_LL_C`, `DF_FR_b_LL_C`, `DF_FR_b2_LL_C`, `DF_FM_b_LL_C`, `DF_FM_b2_LL_C`
- the same six with `_B`

`DF_FM_b2_LL_C` and `DF_FM_b2_LL_B` are the daily twins of today's weekly pass (`TF_FM_b2_LL`). They are judged like the others and named first in the verdict.

Each primary must pass all four conditions:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's.
2. **Half B, W1 and W2:** CAGR above the Nifty's.
3. **H0 2001–06, all stocks:** CAGR above the Nifty's.
4. **All stocks, W1 and W2:** CAGR at least that of the same entry, exit and time version **without the filter** (`DU_b_LL_C`, `DU_b2_LL_B` and so on).

The verdict states how many of the 12 pass. The other 212 variants are reported only.

A pass means "candidate for paper trading"; IA decides. No re-tuning, no extra variants.

## Output

- `data/daily_flip_weekly_trend_result.txt`
- **Code:** in `backtesting/structure_flip.py`:
  - timeframe `"D"`, with K = 3;
  - optional `expiry`, `hl1_bars` and `time_exit` parameters;
  - `weekly_uptrend(panel, kind)`.
  - Defaults are unchanged, so the weekly and monthly results reproduce exactly.
- **Runner:** `tests/run_daily_flip_weekly_trend.py`. It runs after nothing else is loading a panel.
- A dated Results section here, and scorecard rows.

## Results (2026-11-29, run as frozen, on the Oracle server)

The run was restarted on the server after the sandbox reset on 28 Nov interrupted it.
- `data/pit_v2` was rebuilt from the paper-data seed. `prices_adjusted` matches the reference content fingerprint. `universe_monthly` differs only in the known 2000-07 tie order of ranks 460/461.
- All 27 reference checks reproduced, 0 mismatches: A10 against `buystop_mix_result.txt`, and `WF_b_LL` / `WF_b2_LL` against `weekly_flip_exits_result.txt`, in every window and sample.
- Full output: `data/daily_flip_weekly_trend_result.txt`.

**Verdict: 0 of 12 primaries pass.** The primary variants fail the bar. Each cell below is CAGR %. Nifty CAGR: H0 21.19, W2 5.54, W1 10.03.

| Primary | ALL W2 | ALL W1 | B W2 | B W1 | ALL H0 | vs unfiltered W2 / W1 |
|---|---|---|---|---|---|---|
| DF_FM_b2_LL_C | 7.90 | 10.16 | 9.04 | 9.86 | 11.60 | 7.90 ≥ 7.42 / 10.16 < 10.22 |
| DF_FM_b2_LL_B | 6.46 | 12.40 | 7.37 | 7.54 | 9.40 | 6.46 ≥ 5.38 / 12.40 < 12.75 |
| DF_FM_b_LL_C | 8.95 | 12.74 | 9.64 | 7.69 | 14.26 | pass / pass |
| DF_FM_b_LL_B | 9.00 | 10.55 | 8.82 | 5.06 | 12.73 | pass / pass |
| DF_FS_b2_LL_C | 8.49 | 8.73 | 3.82 | 8.67 | 16.87 | pass / fail |
| DF_FS_b2_LL_B | 6.95 | 8.51 | 2.84 | 6.86 | 18.98 | pass / fail |
| DF_FS_b_LL_C | 12.30 | 13.23 | 6.08 | 7.65 | 14.37 | pass / pass |
| DF_FS_b_LL_B | 11.87 | 14.44 | 4.57 | 7.49 | 13.18 | pass / pass |
| DF_FR_b2_LL_C | 4.76 | 6.90 | 5.66 | 5.77 | 14.17 | fail / fail |
| DF_FR_b2_LL_B | 3.89 | 6.94 | 4.50 | 5.63 | 11.08 | fail / fail |
| DF_FR_b_LL_C | 9.83 | 12.03 | 3.75 | 7.55 | 28.05 | pass / pass |
| DF_FR_b_LL_B | 8.93 | 11.01 | 5.19 | 7.31 | 25.58 | pass / pass |

Every primary fails half B in 2019–26: none beats the Nifty there.
- Most also fail the Nifty + 3 bar in 2019–26 and the 2001–06 condition.
- Only the FR primaries beat the Nifty in 2001–06.

**Recorded for information only** (not judged):
- **Stops are tighter than in the weekly flip, but not tight.** In 2019–26, about half of entries risk under 10% (weekly flip: almost none). Only 3–4% risk under 5%.
- **The best variants (informational) are the 130-session time exit (T26_C) ones.**
  - `DF_FR_b_T26_C`: all stocks W2 15.4%, W1 20.4%; half B W2 8.0%, W1 10.1%.
  - `DF_FM_b2_T26_C`: all stocks W2 18.4%, W1 14.7%; half B 12.7% and 15.8%; but max DD up to −45%.
  - Neither was a primary, so neither changes the verdict.
