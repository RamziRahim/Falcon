# Failed breakdown of a support zone (liquidity sweep and reclaim) — pre-registration

**Status: FROZEN on 2026-12-22 09:29 IST** (by IA, as drafted)

## Question

IA, 2026-12-22: a support zone breaks down, the breakdown fails (possibly a liquidity sweep), and price comes back into the zone and goes up. Buy that reclaim, with the stop below the failed low and targets at 1:2 and 1:3. Does that work?

This is the follow-up to `docs/entry_at_exit_preregistration.md` (frozen 20 Dec 2026, support-zone primary passed). In that test, the most common exit was a daily close below the zone (`CLOSE_BELOW`). This test asks what happens when price comes back after such a close.

## Rules (daily bars)

**Zones** are built exactly as in the frozen Entry-at-Exit test (`backtesting/entry_at_exit.py`, 3% height cap, 5% arming rally, 250-session life):
- **Z:** support zones from prior swing lows;
- **R:** old resistance turned support.

1. **Visit.** The zone is armed (price rallied ≥ 5% above its top since its last touch) and a day's low reaches the zone top. This is the same event as an Entry-at-Exit entry.
2. **Breakdown.** Within 10 sessions of the visit, a daily close is below the zone bottom.
3. **Reclaim.** Within W sessions of that breakdown close, a daily close is back above the zone bottom (W5 = 5 sessions, W10 = 10 sessions).
4. **The failed low** is the lowest low from the breakdown day to the reclaim day.
5. **Entry:** at the next open after the reclaim close.
   - No trade if that open is at or below the failed low.
   - No trade if the risk (entry − failed low) ÷ entry is more than 10%. A fall that deep is a real breakdown, not a sweep.
6. **Stop:** a stop order at the failed low. It fills at the stop, or at the open if the stock gaps below it.
7. **Target:** R2 = entry + 2 × risk, or R3 = entry + 3 × risk, as a limit order. It fills at the open if the stock gaps above it.
8. **Time limit:** sell at the next open after 65 sessions (13 weeks).

**Trend filter, universe and portfolio** are exactly as in the frozen Entry-at-Exit test:
- the trend filter is FM (rising 10-month average, last completed month);
- the stock must be in the PIT universe on the entry day;
- 20 slots of 1/20 equity, one position per stock, standard costs;
- the smallest risk is filled first, ties by entity_id;
- delisting is handled as in A10.

A setup is a single attempt: one visit, then one breakdown, then one reclaim. After an entry, the same zone needs a new visit to produce another setup.

## Variants: 8

Names follow the pattern `FBD_<Z|R>_<W5|W10>_<R2|R3>`.

**Count:** 2 zone types × 2 reclaim windows × 2 targets = 8.

**Judged (2 primaries):** `FBD_Z_W10_R2` and `FBD_Z_W10_R3`, IA's two targets on support zones.

The other 6 are reported only.

## Reference checks

1. A10 must reproduce `data/buystop_mix_result.txt`.
2. `EAE_Z_B0_TGT_L4` must reproduce `data/entry_at_exit_result.txt` (CAGR and max DD within 0.05pp) on all stocks, half A and half B, in every window.

If either check fails, the run stops.

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter, `PYTHONHASHSEED=0`.
- **Reported for every variant:**
  - CAGR, max DD, trades, win rate and the exit mix;
  - average risk and holding days;
  - how deep the sweep went below the zone (median %);
  - year by year (all stocks).

## Adoption bar (each primary separately, same as before)

A primary passes only if all three conditions hold:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's in the same window.
2. **Half B, W1 and W2:** CAGR above the Nifty 50's.
3. **H0 2001–06, all stocks:** CAGR above the Nifty 50's.

Nifty 50 CAGR: H0 21.19%, W2 5.54%, W1 10.03%.

The verdict states how many of the two pass. A pass means "candidate for paper trading"; IA decides. No re-tuning, no extra variants.

## Output

- `data/failed_breakdown_result.txt`
- runner `tests/run_failed_breakdown.py`
- a dated Results section here, and scorecard rows.

## Results (2026-12-22, run once as frozen)

**Reference checks:** 18 of 18 match. A10 and `EAE_Z_B0_TGT_L4` reproduce exactly on all stocks, half A and half B in H0, W2 and W1. Full output: `data/failed_breakdown_result.txt`.

Nifty 50 CAGR: H0 21.19%, W2 5.54%, W1 10.03%.

**Verdict: 0 of 2 primaries pass. Both fail every condition.**

| Primary | ALL H0 | ALL W2 | ALL W1 | B W2 | B W1 | Max DD (ALL W1) |
|---|---|---|---|---|---|---|
| `FBD_Z_W10_R2` | −30.14 | −22.51 | −9.18 | −12.46 | −6.22 | −64.7 |
| `FBD_Z_W10_R3` | −21.22 | −21.32 | −5.78 | −12.85 | −4.68 | −58.4 |

**Why it fails:**
- **Win rates sit right at break-even before costs:**
  - at 1:2, 34–37% win (break-even is 33%);
  - at 1:3, 27–30% win (break-even is 25%).
- **Costs then decide it.** Trades are short: 5–9 sessions on average, 800–1,000 a year.
- **Risk is wider:** the average risk to the failed low is about 4%, against about 1% for the Entry-at-Exit zone entry.
- **There is no edge here:** a reclaim after a daily close below the zone behaves like a coin toss sized by the stop.
- **No variant comes close.** The 6 information variants (old resistance; 5-day window) all lose money in every window.
