# Entry at Exit, stage 2: several trendlines, and a second entry at the breakout — pre-registration

**Status: DRAFT — waiting for IA's "freeze"**

## Question

IA, 2026-12-23, looking at CYIENT (Aug–Dec 2026, a rising channel after a breakout):

1. **Several trendlines.** Why only one trendline per stock? The frozen trendline rule kept a far-away line from March alive and never drew the channel's lower line. Allow additional lines.
2. **Two entry points.** The pattern offers two entries: the bottom of the channel (support), then the breakout above the channel top. Use the second point to move the stop, or to buy more, instead of selling at the previous high.

Baseline: `docs/entry_at_exit_preregistration.md` (frozen 20 Dec 2026). `EAE_Z_B0_TGT_L4` passed and is paper track T15; `EAE_T_B0_TGT_L4` failed.

## Change 1 — several live trendlines (`T2`)

Everything is as in the frozen T rule (rising lines only, earliest valid anchor, ≥ 5% rally between the anchors, no close below the line, 0.5%/session slope cap, 2% death margin, 250-session expiry), with two changes:
- **Each newly confirmed swing low P2 draws its own line**, even while other lines are alive. The exception is a swing low that lies within 1% above a live line's value that day: it counts as a touch of that line instead, and no new line is drawn.
- **At most 3 lines are alive per stock.** A new line pushes out the oldest.

Each line is armed, visited and bought on its own, exactly as in the frozen rule. One position per stock still applies.

## Change 2 — what to do at the breakout (stage 2)

Entry 1 is exactly the frozen Entry-at-Exit buy (B0, touches 2–4, FM filter). Its range top H is the frozen target: the highest high between the level's previous touch and the entry.

Three ways to handle the breakout:

| Code | Rule |
|---|---|
| `S` | **Sell at H.** This is the frozen rule, kept as the baseline. |
| `M` | **Move the stop.** No sale at H. When a daily close is above H (the breakout), the exit rule changes to a daily close below the higher of (a) H and (b) the latest confirmed daily swing low after the breakout. The sale is at the next open. Before the breakout, the frozen loss exit applies. |
| `A` | **Add.** As `M`, and also buy a second equal unit (1/20 of equity, if a slot is free) at the next open after the breakout close. Both units then share the `M` exit and are sold together. |

**Time limit:** 65 sessions from entry 1. Under `M` and `A`, once the breakout has happened, the limit restarts as 65 sessions from the breakout.

## Variants: 6

Names follow the pattern `EAE2_<Z|T2>_<S|M|A>`.

**Count:** 2 levels (Z, T2) × 3 breakout rules = 6. All use B0, touches 2–4 and FM.

**Judged (3 primaries):**
- **`EAE2_T2_S`:** does the multi-line trendline fix the trendline version? It is judged on the usual bar.
- **`EAE2_Z_M` and `EAE2_Z_A`:** does the second entry point improve the support-zone strategy? Each is judged on the usual bar, plus it must beat `EAE_Z_B0_TGT_L4` (all stocks) in both W2 and W1.

`EAE2_T2_M` and `EAE2_T2_A` are reported only. `EAE2_Z_S` is the reference: it must equal `EAE_Z_B0_TGT_L4`.

## Reference checks

1. A10 must reproduce `data/buystop_mix_result.txt`.
2. `EAE2_Z_S` must reproduce `EAE_Z_B0_TGT_L4` in `data/entry_at_exit_result.txt`, on all stocks, half A and half B in every window, within 0.05pp.

If either check fails, the run stops.

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter, `PYTHONHASHSEED=0`.
- **Reported for every variant:** CAGR, max DD, trades, win rate, exits, holding days, the share of trades that reached the breakout, and year by year.
- **Also reported:** the CYIENT 2026 chart with the T2 lines drawn.

## Adoption bar

The usual three conditions:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's.
2. **Half B, W1 and W2:** CAGR above the Nifty 50's.
3. **H0, all stocks:** CAGR above the Nifty 50's.

For `EAE2_Z_M` and `EAE2_Z_A`, add a fourth condition:

4. **All stocks:** CAGR above `EAE_Z_B0_TGT_L4`'s in both W2 (22.73) and W1 (20.84).

Nifty 50 CAGR: H0 21.19%, W2 5.54%, W1 10.03%.

A pass means "candidate for paper trading", or for replacing T15's exit; IA decides. No re-tuning, no extra variants.

## Output

- `data/eae_two_stage_result.txt`
- runner `tests/run_eae_two_stage.py`
- a dated Results section here, and scorecard rows.
