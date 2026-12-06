# Phase 1b audit (Fable 5.2, adversarial) — 7 Dec 2026

## 1. HIGH — Conclusion (c) rests on an unequal search
Direct+loops is anchored to one departure (06-28); direct alone varies departure. At B3 a direct departure on 06-14 costs 3696.1, leaving 32 m/s for loops. Reusing the optimum's extra-burn curve on every family date (my extrapolation, not a T2 run) gives direct+loops 05-21..07-06, about 46 days, earlier than the flyby's 05-31. "The Moon adds earlier dates (union 37)" is unsupported.
**Fix:** run `loops` from each direct family date within budget (at least 06-08..06-20) before any B3 statement; until then write "anchored at each family's optimum; lower bounds". As computed, the flyby's unique days over both direct options are 4 (05-31..06-03), not 7.

## 2. HIGH — "Refined direct optimum" is not established
- The family is not smooth: 3679.77, 3678.85, 3680.11, 3678.02, 3683.07 (06-22..06-30); inclination jumps 30.566 to 30.738 and arrival 5 Jan to 8 Jan. The warm start changed branch at 06-28; rows up to 06-26 are on the old branch.
- The "free" solve returned the same epoch to the millisecond (00:10:16.791) and a total 0.03 m/s above the fixed row. It did not move: the launch variable (0.01-day scale, eps 1e-3) has a gradient SLSQP cannot see.
- A parabola through 06-26/28/30 puts the minimum near 06-27.6 at about 3677.9, possibly lower.
- No refinement code is committed. Committed code plus data gives 3678.8 / 108.3 and B2 union 28, not 3678.0 / 107.5 / 27.
**Fix:** fixed-epoch scan 06-24..07-01 at 0.5-day steps, swept both ways from 06-28, keep each date's minimum; commit it; pass the optimum into `summarise_comparison`. Report "107 to 108 m/s, direct optimum provisional". Time of day is immaterial for direct (no launch site modelled).

## 3. MEDIUM — Inclination bias: about 7 to 10 m/s for direct
Ascent penalty is about 1.05 × 465.1 × (cos 28.5° − cos i): 2.0 m/s at 29.0°, 9.5 at 30.75°, 11.5 at 31.2°. Net bias for direct: about 7.5 m/s at the optima, 9.5 on loop dates. The saving becomes about 115 m/s ascent-equivalent; (a) and (b) are strengthened; at a fixed 3728.0 budget direct drops 30 to 28 days and direct+loops 24 to 23. No conclusion flips.
**Fix:** replace "an amount not computed here" with these numbers and a penalised column. Correct the cap: code gives 31.2° (`round(30.75+0.5, 1)`), protocol says 31.0°.

## 4. MEDIUM — Counting
- B2 direct "2 days" is an artefact; report "1 (by construction)", union 26.
- B3 direct 30 is fair (interpolated crossings 06-07.3 and 07-07.8). Union logic is right; each 2-day point covers d−1 and d (undocumented).
- Flyby "25 days" spans 26 dates; 06-24 was never run. Direct "24" lost 06-03 to non-convergence (36.2°, −45.5 m/s), not physics.
- The cap is active on 18/24 flyby and 17/23 direct loop dates, so loop costs are cap-driven. Add a cap sensitivity run.

## 5. Stated conclusions
(a) Holds: direct minimum is 57 m/s above B1. (b) Holds in T2 but is partly tautological; write "a rocket with zero margin over direct". (c) "Direct alone gives 30 days" holds; the union claim does not.

## 6. Missing or overclaimed
T2 only, GMAT pending (the protocol requires it before any claim); one window; flyby-no-loops is one stored point against a 21-point direct family; only one of the two DE442 flyby optima (3570.5, 3569.8) is used; day 25 sits on the 450,000 km apogee ceiling; impulsive burns, no split-burn or finite-burn loss; loops add radiation-belt passes and flight time; 3-loop run unfinished; compare.py has no tests or CLI.
