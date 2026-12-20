# Entry at Exit (Trader Sasi), daily swing version — pre-registration

**Status: FROZEN on 2026-12-20 10:36 IST** (by IA, defaults and trendline rules as drafted)

## Question

Trader Sasi's "ENTRY at EXIT" method (YouTube @tradersasi1306) buys exactly where other traders keep their stop-losses: at a previous low, a support zone or a trendline. The idea is that price dips there to take those stops and then turns up.

He claims:
- about 80% of these trades work (Part 2);
- 95% of the time price closes back above the level (Part 1).

He trades it intraday (1-hour trend, 5-minute entries). In the stock-selection video he applies the same rules to daily charts.

**Question:** does a mechanical daily version, traded on NSE stocks with Falcon's portfolio rules, beat the Nifty by the usual margin?

**Sources:** IA supplied the transcripts and 8 screenshots on 2026-12-20. Rules were taken from:
- Part 1 (EUR/JPY);
- Part 2 (Nifty);
- Part 3 (14 Nifty 50 stocks);
- "Trade edukka bayama";
- "How to select stocks / swing trading" (Mahindra & Mahindra daily).

Extraction notes: `docs/entry_at_exit_source_notes.md`.

IA accepted the proposed defaults on 2026-12-20 ("default"). IA also asked for trendlines to be included and coded as well as possible ("sharpen your trendline drawing skills").

## His rules, as read

1. Mark only a few levels near price: previous swing lows, support zones and trendlines.
2. Buy when price comes back to the level. If it never comes back, there is no trade. Nothing is bought in the middle of a range.
3. There is no fixed stop. He exits only when a candle body closes decisively below the level. Wicks through the level are ignored.
4. Trade with the higher-timeframe trend.
5. Target the opposite side of the range or the previous high.
6. Prefer the 2nd visit to a level. The 4th visit needs caution and the 5th is risky. (His M&M zones worked on 5+ touches, so both are tested.)

## Mechanical rules (daily bars, k = 3 swing points, as in the daily flip tests)

A swing low is a session whose low is below the lows of the 3 sessions on each side. It is known only at the close 3 sessions later. Swing highs are defined the same way.

### Levels

There are three level types. Each is tested separately.

**Z — support zone.**
- **Creation:** a confirmed swing low starts a zone.
  - The bottom is the swing low.
  - The top is the bottom of that candle's body, kept between 0.5% and 3% above the low.
- **Joining:** a later swing low joins the zone if the widened zone would still be at most 3% tall (top ÷ bottom ≤ 1.03).
- **Widening:** during a visit, a wick below the bottom widens the zone, but only while it stays at most 3% tall.
- **Death:** the zone ends when a daily close is more than 2% below its bottom, or when it has gone 250 sessions without a touch.

**R — old resistance turned support.**
- **Creation:** a confirmed swing high that is also the highest high of the prior 60 sessions starts a zone.
  - The top is that high.
  - The bottom is the top of that candle's body, kept between 0.5% and 3% below the high.
- **Flip:** the zone becomes a buy level once a daily close is above its top. The high itself counts as touch 1.
- **Death:** as for Z. An unflipped zone also expires after 250 sessions.

**T — rising support trendline.**
- **Drawing:** a line is drawn when a new swing low P2 is confirmed and no line is alive. Its first anchor P1 is the **earliest** swing low that meets all of these:
  1. it lies within 250 sessions before P2 and at least 10 sessions before it;
  2. it is lower than P2, so the line rises;
  3. the slope is at most 0.5% of P1 per session;
  4. no daily close between P1 and today is below the line (wicks are allowed);
  5. between P1 and P2, price rallied at least 5% above the line.
- **Life:** the line stays alive until a daily close is more than 2% below it, or it goes 250 sessions without a touch. Only then is the next line drawn.
- **Touches:** P1 and P2 are touches 1 and 2.

### Entry (all level types)

- **Arming:** a level is armed once a daily high is at least 5% above its top (for T, above the line's value that day) since its last touch. That rally is what separates one visit from the next.
- **A visit:** an armed level is visited when a day's low reaches its top (T: the line). The visit is the next touch, and the level is disarmed.
- **Buy:** on that same day at min(open, top) (T: min(open, line)), as a resting limit order.
  - No trade if the stock opened below the zone bottom (T: below the line).
- **Trend filter:** the stock's last completed monthly close (month end ≤ the previous session) must be above its 10-month average, and that average must be above the previous month's. This is FM, exactly as frozen in `docs/weekly_flip_trend_filter_preregistration.md`.
- **Universe:** the stock must be in the PIT universe on the entry day.
- **Touches:** L4 buys only on touches 2–4; LA buys on any touch from 2.

### Exits

- **Loss exit (close-based, no stop order):** sell at the next open if a daily close is below:
  - level × (1 − buffer);
  - where the level is the zone bottom fixed at entry (Z, R) or the line's value that day (T);
  - and the buffer is B0 = 0%, B1 = 1% or B2 = 2%.
  - The entry day's own close counts.
- **Profit exit:**
  - **TGT:** a limit sell at the target, the highest high between the level's previous touch and the entry (the top of the range he aims for). It fills at the open if the stock opens above the target.
  - **TRL:** no target. Each newly confirmed swing low that is above the current exit level raises the exit level to that low. Then the same close-below rule and buffer apply.
- **Time limit:** sell at the next open after 65 sessions (13 weeks).
- **Delisting:** a delisted stock is exited at its last close − 5%, as in A10.

### Portfolio

- 20 slots, each 1/20 of equity at entry and limited by cash. One position per stock.
- Costs use the standard CostModel and Ledger.
- When more fills arrive on one day than there are free slots, the smallest risk goes first, measured as (entry − level) ÷ entry. Ties go by entity_id.

## Calibration (before freezing, on M&M only)

The detector (`backtesting/entry_at_exit.py`) was checked against Sasi's own M&M daily drawings. Charts: `data/entry_at_exit_mm_calibration.pdf`.

**Z zones:**
- The code finds 1195–1235 (his box: 1215–1235, 2022–23).
- It finds about 735–760 (his box: 735–755, 2021).
- The Sep 2024 buy is at about 2690–2700; his was at the prior low near 2620. Price then went to 2950+.

**Trendlines:**
- The first version (most recent anchor, any slope) drew dozens of short and falling lines.
- The rules above were tightened: rising lines only, earliest anchor, a real rally between anchors, one live line at a time, and a 1-year expiry.
- The result is one long line at a time, like a hand-drawn one; for example, M&M Apr → Sep 2024.

All of these parameters (3%, 0.5%, 5%, 2%, 250, 60, 10, 0.5%/session) are fixed now and will not be tuned after the run.

## Variants: 36

Names follow the pattern `EAE_<Z|R|T>_<B0|B1|B2>_<TGT|TRL>_<L4|LA>`.

**Count:** 3 levels × 3 buffers × 2 profit exits × 2 touch rules = 36. All use the FM trend filter.

**Judged (2 primaries):**
- `EAE_Z_B0_TGT_L4`, his core method;
- `EAE_T_B0_TGT_L4`, the trendline version IA asked for.

The other 34 are reported only.

## Reference check

A10 must reproduce `data/buystop_mix_result.txt` within 0.05pp on all stocks, half A and half B, in every window. Otherwise the run stops.

## Runs

- **Windows:** H0 2001-01-01 → 2006-12-31, W2 2008-01-01 → 2017-12-31, W1 2019-01-01 → 2026-10-30. Levels use data from before each window; trades start inside it.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter, `PYTHONHASHSEED=0`.
- **Reported for every variant:**
  - CAGR, max DD, trades and win rate;
  - the exit mix;
  - average risk (entry − level) ÷ entry, and holding days;
  - entries by touch number;
  - for his two claims, the share of entries whose entry-day close was back above the level, and the share of trades that hit the target (TGT);
  - year by year (all stocks).

## Adoption bar (each primary separately)

A primary passes only if all three conditions hold:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's in the same window.
2. **Half B, W1 and W2:** CAGR above the Nifty 50's.
3. **H0 2001–06, all stocks:** CAGR above the Nifty 50's.

Nifty 50 CAGR: H0 21.19%, W2 5.54%, W1 10.03%.

The verdict states how many of the two pass. A pass means "candidate for paper trading"; IA decides. No re-tuning, no extra variants.

## Output

- `data/entry_at_exit_result.txt`
- **Code:**
  - module `backtesting/entry_at_exit.py`;
  - runner `tests/run_entry_at_exit.py`;
  - charts `tools/eae_charts.py`.
- A dated Results section here, and scorecard rows.
