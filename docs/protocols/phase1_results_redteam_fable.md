# Red-team: launch period and phasing loops (final claims)

GMAT numbers taken as reported (logs not in repo).

## Verified exact
- Phase 0 table: all 8 values equal `own_minimum_plus_50` (30.5/1.75, 37.0/2.5, 34.0/4.25, 25.5/2.0).
- Loops: 24 rows, all feasible, SLSQP success; median 7.11, max 30.77 m/s; none above 50 or flagged.
- Every row: inclination 28.5-29.0; launch perigee 200.0 km; apogees 127,543-450,000 km; moon_min >= 175,410 km.

## Major

**M1. "1 to 25 days before" is wrong.** Rows run 2 to 25 days early (2035-06-23 back to 05-31). Day 1 was never run (shortest loop period 1.834 d).
Fix: "each of the 24 daily launch dates from 2 to 25 days before... (one day early is not reachable: the shortest allowed loop is 1.8 days)".

**M2. The burn is split, and the text hides it.** `burn_launch_ms` 2951-3125 plus `burn_depart_ms` 445-620 m/s at a perigee 2 to 25 days after launch. "Extra burn 7 m/s" is true only for impulsive totals.
Fix: add "The loops move 445 to 620 m/s of the departure burn to a perigee 2 to 25 days after launch. That needs a restartable stage or the spacecraft's own engine; finite-burn losses and stage mass are not modelled."

**M3. "25 against 1" mixes measures.** The JSON's own baseline note says to compare with Phase 0 `moon` = 1.75 days (T1, 0.25-day bins). "1" is the stored date counted as a grid point. The loop count is 25 point solutions at one fixed time of day on a 1-day grid, not a measured continuous period.
Fix: "25 daily launch dates (24 with loops plus the stored date, 24 June missing) within 50 m/s at T2. The single flyby alone has about 2 days at T1 (1.75); the two are different trust levels and grids."

**M4. Direct comparison missing (protocol red-team check 1).** Direct already has 30.5 days within 50 m/s without loops, and loops would widen it too. Protocol checks 2 (neighbour restarts) and 3 (Oliveira) show no recorded outcome.
Fix: add "Loops do not make the flyby's period longer than a direct launch's (30.5 days, T1); they would widen a direct launch as well. Checks 2 and 3 not yet done."

## Moderate

**m5. Active bounds.** 17 of 24 rows sit on the 29.0° cap and 4 on 28.5°; 9 two-loop rows sit on the 180 km intermediate-perigee floor (drag unmodelled); day 25 sits on the 450,000 km ceiling and jumps 17.7 to 30.8 m/s, a likely poor local optimum. State that costs depend on these limits.

**m6. GMAT cases are the easy ones.** Days 2, 9, 13 (extras 1.5, 5.7, 3.8 m/s); none near day 12 or 24-25. Call them "three low-cost cases", not "representative". Say plainly: "1 of 24 dates is T3; 2 failed the flyby gate by 1.45 and 1.61 km; 21 untested."

**m7. Phase 0 resolution.** The survey's 45 m/s energy step is about the 50 m/s threshold, so 1.75-4.25 days is barely resolved. Stated in the JSON, not the CHANGELOG.

**m8. Missing caveats:** 3-loop non-convergence is stated (good); launch-site RAAN/time of day (all rows fix 08:01:37 TDB), repeated radiation-belt passes, Earth oblateness over 25 days, navigation errors: not stated.

## Figure
Data match. Problems: panel a (T1) and panel b (T2) carry no trust labels; "Flyby alone: 2 to 4 days" rounds 1.75-4.25; panel b omits the missing day 1 and any direct reference. Add T1/T2 labels and "day 1 not reachable".

## Not overclaimed
"Not a discovery" is stated. No text claims a 25-day window for a rocket sized at the direct minimum; M2 and M3 could let a reader infer it.
