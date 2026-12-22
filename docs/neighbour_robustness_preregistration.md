# Robustness test for two after-the-fact winners — pre-registration

**Status: DRAFT — waiting for IA's "freeze"**

## Question

IA, 2026-12-22: "test the pending 2". These are two variants that met the adoption bar but were reported for information only, so they were never judged:

| Candidate | From | ALL H0 / W2 / W1 | Half B W2 / W1 |
|---|---|---|---|
| `EAE_R_B0_TGT_L4`: Entry at Exit on old resistance turned support | `docs/entry_at_exit_preregistration.md` | 85.24 / 34.53 / 26.39 | 26.82 / 18.74 |
| `FQ_W_QF_N_b_LL`: weekly flip, fresh-flip rule (HL1 within 8 weeks of the break), breakout entry, LL exit, no trend filter | `docs/flip_quality_rules_preregistration.md` | 24.6 / 18.3 / 18.2 | 16.4 / 13.9 |

**Why not simply rerun them.** Every window and both halves have already been seen, so a rerun would print the same numbers. The danger with a variant picked after the fact is that it won by luck of its exact settings. This test asks:

> Do small, fixed changes to each candidate's settings still pass the same bar?

If only the exact settings work, the result was probably luck.

## Neighbours (each changes one setting; everything else exactly as in the source test)

**`EAE_R_B0_TGT_L4`: 6 neighbours.** In the source test, the range-top lookback is 60 sessions, the zone height cap 3% and the arming rally 5%.

| Name | Change |
|---|---|
| `R_TOP40` | Range-top lookback 40 sessions |
| `R_TOP90` | Range-top lookback 90 sessions |
| `H2` | Zone height cap 2% |
| `H4` | Zone height cap 4% |
| `ARM3` | Arming rally 3% |
| `ARM7` | Arming rally 7% |

**`FQ_W_QF_N_b_LL`: 4 neighbours.** In the source test, the fresh-flip limit is N = 8 weeks.

| Name | Change |
|---|---|
| `N5` | N = 5 weeks |
| `N6` | N = 6 weeks |
| `N10` | N = 10 weeks |
| `N12` | N = 12 weeks |

Each setting is a new optional parameter. It defaults to the current value, so the source tests are unchanged.

## Reference checks

1. A10 must reproduce `data/buystop_mix_result.txt`.
2. `EAE_R_B0_TGT_L4` must reproduce `data/entry_at_exit_result.txt`.
3. `FQ_W_QF_N_b_LL` must reproduce `data/flip_quality_rules_result.txt`.

Each check covers all stocks, half A and half B in every window, with CAGR and max DD within 0.05pp. If any check fails, the run stops.

## Runs

- **Windows:** H0 2001–06, W2 2008–17, W1 2019-01-01 → 2026-10-30.
- **Samples:** all stocks, half A and half B. Data `data/pit_v2`, no ethical filter, `PYTHONHASHSEED=0`.

## Adoption bar

**For each neighbour,** the usual three conditions:
1. **All stocks, W1 and W2:** CAGR at least 3.0 percentage points a year above the Nifty 50's.
2. **Half B, W1 and W2:** CAGR above the Nifty 50's.
3. **H0, all stocks:** CAGR above the Nifty 50's.

**A candidate is CONFIRMED when** its own reference run reproduces, and:
- `EAE_R_B0_TGT_L4`: at least **4 of its 6** neighbours meet all three conditions;
- `FQ_W_QF_N_b_LL`: at least **3 of its 4** neighbours meet all three conditions.

Otherwise it is NOT CONFIRMED.

A confirmed candidate becomes a candidate for paper trading; IA decides. No re-tuning, no extra neighbours.

## Output

- `data/neighbour_robustness_result.txt`
- runner `tests/run_neighbour_robustness.py`
- a dated Results section here, and scorecard rows.
