# Higher-low entries with a breakout checkpoint — pre-registration

**Status: FROZEN on 2026-11-29 13:29 IST** (by IA, with the deep-stop variant added)

## Question

IA (2026-11-29): buy at the higher low (entries a / a2) on weekly and daily flips, and use the breakout level as a checkpoint. Two exit ideas:
- **Variant 1:** when price reaches the breakout level, move the stop to cost.
- **Variant 2:** sell the whole position at the breakout level.

Every trade is closed when its time window ends, whatever happens:
- daily flips: **2 weeks**;
- weekly flips: **2 months**.

The idea comes from `data/higher_low_followthrough*.txt` and `data/breakout_pullback.txt`, both dated 2026-11-29:
- about half of higher-low buys reach the breakout level;
- about 1 in 5 daily breakouts fall back below the higher low within 2 weeks.

## Rules

Everything not listed here is as frozen in:
- `docs/structure_flip_preregistration.md`
- `docs/weekly_flip_exits_preregistration.md`
- `docs/weekly_flip_trend_filter_preregistration.md`
- `docs/daily_flip_weekly_trend_preregistration.md`

| Item | Rule |
|---|---|
| Setups | Weekly flips (swings k = 2) and daily flips (k = 3, calendar-time version C), first (a) and second (a2) higher low |
| Entry | Next open after the higher low is confirmed, only if that open is above the stop (as a / a2 today) |
| Stop | 1% below the setup's higher low |
| Breakout level | The setup's `hh`, the level b / b2 buy-stops sit on. It is "reached" on the first session whose high is above it, from the entry session on. |
| **Window** | **Daily: 10 sessions. Weekly: 42 sessions (2 months).** Any position still open is sold at the open of session entry + window. |
| Sizing, slots, tie-break, costs, universe, data | Unchanged: 1/20 of equity, 20 slots, largest prior fall first, data `data/pit_v2` |

**Variant 1 (`BE`): stop to cost.** When the breakout level is reached, the stop is raised to the entry price, from the next session. Stops only move up. The trade then ends by the first of:
- the stop;
- the window;
- one of these exits, each run separately:
  - **STR:** trail 1% under each higher swing low of the same timeframe;
  - **R2 / R3:** target at 2× / 3× the original risk;
  - **LL:** a close below the latest confirmed swing low (same timeframe), sold at the next open;
  - **H2 / H3:** half sold at 1R / 1.5R, the rest at 1:2 / 1:3;
  - **WIN:** no other exit; held to the window.

**Variant 2 (`TP`): take profit at the breakout.** The whole position is sold at the breakout level, or at the open if the open gaps above it. Otherwise the trade ends at the stop or the window.

**Baseline (`PL`):** plain a / a2 with the same seven exits and the same window, and no breakout rule. It is used for condition 4.

**Filters:** each variant runs two ways.
- **N:** no filter.
- **FM:** a trend filter. On weekly flips, the stock's monthly close must be above a rising 10-month average. On daily flips, its weekly close must be above a rising 10-week average.

**Stop variant (IA, 2026-11-29): deep stop (`DS`).** This is the same set of 15 rules with a lower stop:
- **First flip (a):** 1% below the downtrend's latest lower low (`L2`).
- **Second flip (a2):** 1% below the first higher low (HL1).

Other rules for the deep stop:
- The entry still needs the open to be above this stop.
- R2 / R3 / H2 / H3 use this wider original risk.
- The usual stop is called `HS` (1% below the setup's higher low).

## Variants: 240

Names follow the pattern `HB_<W|D>_<HS|DS>_<N|FM>_<a|a2>_<rule>`, for example `HB_D_HS_FM_a_BE_LL`.

**Rules:**
- `BE_STR`, `BE_R2`, `BE_R3`, `BE_LL`, `BE_H2`, `BE_H3`, `BE_WIN`
- `TP`
- `PL_STR`, `PL_R2`, `PL_R3`, `PL_LL`, `PL_H2`, `PL_H3`, `PL_WIN`

**Count:** 2 timeframes × 2 stops × 2 filters × 2 entries × 15 rules = 240.

**Reference checks** (the run stops on any mismatch beyond 0.05pp):
- A10 must reproduce `data/buystop_mix_result.txt`.
- `WF_a_LL` and `WF_a2_LL` (weekly, unchanged code path) must reproduce `data/weekly_flip_exits_result.txt`.

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B.
- **Reported for every variant:**
  - CAGR, max DD, trades and win rate;
  - the exit mix;
  - the share of trades that reached the breakout level;
  - the average holding time;
  - year by year (all stocks).

## Adoption bar

**Judged: 32 primaries.** These are `BE_LL` and `TP` for:
- each timeframe (W, D),
- each stop (HS, DS),
- each filter (N, FM),
- each entry (a, a2).

Each primary must pass all four conditions:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's.
2. **Half B, W1 and W2:** CAGR above the Nifty's.
3. **H0 2001–06, all stocks:** CAGR above the Nifty's.
4. **All stocks, W1 and W2:** CAGR at least that of the plain counterpart with the same timeframe, stop, filter and entry:
   - `BE_LL` against `PL_LL`;
   - `TP` against `PL_WIN`.

The verdict states how many of the 32 pass. The other 208 variants are reported only.

A pass means "candidate for paper trading"; IA decides. No re-tuning, no extra variants.

## Output

- `data/higher_low_breakout_checkpoint_result.txt`
- **Code:** in `backtesting/structure_flip.py`, optional `run_flip` parameters, with defaults unchanged:
  - `be_at_breakout`
  - `tp_at_breakout`
  - `max_hold`
  - `stop_key` (`"hl"` or `"deep"`)
  - `find_signals` also records `deep`: `L2` for first flips, HL1 for second flips.
- **Runner:** `tests/run_higher_low_breakout_checkpoint.py`
- A dated Results section here, and scorecard rows.

## Results (2026-11-29, run as frozen)

All 27 reference checks reproduced, 0 mismatches: A10 against `buystop_mix_result.txt`, and `WF_a_LL` / `WF_a2_LL` against `weekly_flip_exits_result.txt`. Full output: `data/higher_low_breakout_checkpoint_result.txt`.

**Verdict: 0 of 32 primaries pass.** All primary variants failed the bar.
- No primary beats the Nifty in any period.
- No primary beats its plain counterpart in both periods.
- **Weekly primaries:** ALL CAGR between −6.1% and +8.1%.
- **Daily primaries:** every one loses money, at −3% to −21% a year.

**Why**, with all stocks in W1 as the example:
- **Stop to cost (`BE`) turns winners into scratches.**
  - About 57% of weekly a-entries reach the breakout. Almost every breakout then retests below the breakout level (`data/breakout_pullback.txt`), so the cost stop is usually hit.
  - `HB_W_HS_FM_a_BE_LL`: win rate 21% (plain `PL_LL`: 40%), with 696 of 962 exits at the stop.
- **Take profit at the breakout (`TP`) caps the wins below the losses.**
  - Daily `HB_D_HS_FM_a_TP`: 50% winners, but average win +3.0% against average loss −4.2% after costs. The average hold is 3.5 sessions.
  - Weekly deep-stop `TP`: 66% winners, but +6.0% against −10.2%.
- **The 2-week / 2-month window costs money on its own.**
  - Plain daily a-entries with a 10-session window lose 5–13% a year.
  - Weekly plain `HB_W_HS_FM_a_PL_LL` makes 3.7% / 7.2%, against 17.3% for the same entry with no window in the weekly-flip-exits test (half A W1).
- **Deep stop (`DS`) is better than the higher-low stop on weekly, but still short of the bar.**
  - The best variant overall is `HB_W_DS_FM_a_PL_LL`, a plain weekly entry with the deep stop and no checkpoint: ALL 15.2 / 6.6 / 11.3. It is reported only.
  - Its average risk to the stop is about 28%.

The checkpoint rules lower returns in every judged pair. They do not reduce losses enough to make up for the gains they cut.
