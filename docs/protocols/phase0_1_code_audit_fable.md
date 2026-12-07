# Code and physics audit: `window_width.py` (Phase 0) and `loops.py` (Phase 1)

Auditor: Claude Fable 5.2, 6 Dec 2026. Branch `feat/launch-period-and-phasing-loops`. No repo files changed; scratch in `/tmp/aud`.
`loops.py` was edited while I audited (331 → 338+ lines, SLSQP `ftol` 1e-10 → 1e-8). Line numbers are from the latest working copy.

## Verdict

No critical error. The loop physics and signs are right, and I confirmed them by independent forward propagation. Four major issues make reported numbers misleading rather than wrong.

## What I ran

- `pytest tests/test_launch_period_and_loops.py`: 6 passed.
- Regenerated the 2035 survey grid; `launch_period` reproduces the shipped `data/launch_period/launch_period_2035.json` exactly.
- Solved 17 loop cases for 2035. All were feasible.

| Loops | Lead (days) | Extra Δv (m/s) | Launch inclination (deg) |
|---|---|---|---|
| 1 | 2 to 12 (all 11 dates) | 0.4 to 7.4 | 28.5 to 30.9 |
| 2 | 13 / 19 / 25 | 2.6 / 12.6 / 23.3 | 29.5 / 29.7 / 35.1 |
| 3 | 30 / 37 | 57.5 / 11.3 | 36.2 / 39.3 |

## Confirmed correct

- **Apogee trim sign** (`loops.py:173`): `v_before = v_after − dv·v̂` is right, since an along-track trim keeps direction and r·v = 0. Flying three 1-loop solutions (2, 8, 12 days) forward from the launch state with the trims applied, at rtol 1e-12, reached the stored departure state within 0.02 to 1.1 km and 0.01 to 0.9 m/s. That is about 0.1 s of timing.
- **Launch burn** (`:183`): the perigee is found by an r·v = 0 event, so v ⟂ r and `|v| − sqrt(mu/r)` is right.
- **Departure burn** (`:159`): the vector difference is right. The radial tilt lowers the incoming perigee by under 1 mm.
- **Single-burn baseline** (`:103`): all four stored states are true perigees (flight-path angle about 1e-13 mrad). 2035 is at 200.0001 km and reproduces `departure_dv_kms` (3570.53 m/s) exactly. In pure Kepler the extra is 0, so the comparison is fair in Δv terms.
- **Finite differences**: forward-difference derivatives of every constraint agree to 4 or 5 digits for eps from 1e-6 to 1e-3. Gradient noise at eps = 1e-4 is not a problem.
- **`flyby_of_bin` lexsort** and the budget arithmetic are correct.

## Major

1. **Launch inclination is unbounded above and unpriced** (`loops.py:205`, `:249`). Lunar and solar perturbations push the launch-orbit inclination to 35 to 39° on long loops, against 28.50° for the single burn. From a 28.5° latitude site that costs the rocket roughly 10 m/s at 31°, 33 m/s at 36° and 49 m/s at 39° of Earth-rotation benefit. That is as large as the reported extra Δv and is not in it.
   Fix: add an upper bound (say 28.5° + 1°), or add the azimuth penalty to `extra_dv_ms`, and show inclination in the summary.

2. **The headline compares two different baselines** (`loops.py:331-343`; protocol "Headline"). Loop extra Δv is measured from the stored T2 flyby burn (3570.5 m/s). Phase 0 budgets are measured from the T1 direct minimum (3681.0 m/s); the T1 Moon minimum is 3592.9 m/s. "Extra ≤ 50 m/s" therefore matches Phase 0's `own_minimum_plus_50.moon` (1.75 days), not the "+50 m/s" row (5.0 days).
   The summary also never computes the declared headline count. It reports median and worst over all feasible rows, including values above 60 m/s (the 30-day case at 57.5 m/s is close) that the protocol says to investigate, not report.
   Fix: compute `days_extra_le_50`, flag rows outside 0 to 60 m/s, and state the matched Phase 0 figure.

3. **The Moon curve includes a powered-flyby burn but is called a "departure burn" and a "rocket budget"** (`window_width.py:9`, `:60-71`). `best` is the LEO burn plus the flyby cost, up to 217 m/s inside the +50 budget. Counting ballistic flybys only (≤ 1 m/s), 2035 Moon days fall from 3.5 / 4.0 / 5.0 / 6.25 to 2.75 / 2.75 / 4.25 / 5.25.
   Fix: relabel as total Δv and add a ballistic-only column.

4. **Survey energy resolution is coarser than the margins** (`search421.py:9`). The C3L step of 1 km²/s² is 45 m/s of LEO burn, while margins step by 25 m/s. Moon-day differences between +0, +25 and +50 are not resolved.
   Fix: interpolate in C3L or refine to ≤ 0.25 near the optimum; otherwise state the resolution in the output.

## Minor

5. **Day counts are points × step** (`window_width.py:108-109`). Direct at +0 is always 0.5 day by construction; the true measure is 0. With linear interpolation I get Moon 3.02 / 3.80 / 4.94 / 6.54 days (shipped 3.5 / 4.0 / 5.0 / 6.25) and direct 0 / 22.64 / 30.74 / 41.79 (shipped 0.5 / 22.5 / 30.5 / 42.0). The bias is at most 0.5 day and favours the Moon at tight margins. The 0.25 versus 0.5 day grids are not otherwise a problem.
6. **`_intervals`** (`:49`, `:53`) treats direct samples as left-edge bins and prints an exclusive end as a date, so an end date can read one day late.
7. **`_seg` events** (`loops.py:130-149`). Apsis events are not terminal, so every call integrates on to `max_days` (3 to 4 times the needed work) and past the `Bodies` spline, which extrapolates silently (`:113`, `:312`). Results before that point are unaffected. `if te < t_hit` is dead code because `hit` is terminal. Apsides are classified by radius only; use the event direction too. The 60,000 km split and the 0.05-day step are safe for the declared apogee range.
8. **`_moon_min`** (`:194-198`). 400 samples overestimate the minimum by up to 13 km (measured), against a 1 km feasibility tolerance. It skips the first 0.05 day and ignores `t_start_days`. The time range is otherwise right. No tested case was near the limit (smallest 148,930 km). Fix: refine around the argmin.
9. **SLSQP formulation**. `|trim|` is not smooth at 0 (`:186`; one 3-loop trim ended at −0.0001). The 50 / ±100 jumps (`:163`, `:203-213`) and the lack of bounds can cause false "infeasible" results. Feasibility is rechecked afterwards, so the effect is conservative. Fix: split trims into bounded ± parts.
10. **Protocol gaps**. Warm starts replace the declared 1-D seed (`:319`); for 1 loop both gave identical results. The 1-day lead is dropped silently from `dates_tried`. Inequality tolerances (0.5 km, 100 km, 1 km, 1e-3°) are undeclared. `trust_level` is "T2" for the whole file if any row passes. The `ftol` change is not in "Changes after the first run".
11. **Inclination frame**. It is measured against the J2000 equator, about 0.2° from the 2035 true equator, with a 1e-3° tolerance.
12. **Tests**. None runs `evaluate`, `_seg` or `solve`. Add a Kepler-only case (extra = 0) and the forward-closure check.
