# Protocol: direct launch with loops vs Moon flyby with loops (Phase 1b)

Committed on 7 December 2026, before any Phase 1b run. It closes red-team checks 1 to 3 of `phase1_loops.md`.

## Question

Phasing loops widen any launch's period, not only a lunar flyby's. For the 2035 window, how many launch days does each of the four options give, at the same rocket budget?

1. direct, no loops
2. direct with loops
3. Moon flyby, no loops
4. Moon flyby with loops

## Method (all T2: Sun-Earth-Moon near Earth, then heliocentric, DE442)

1. **Direct optimum.** `sarin optimize`'s direct step (`fd_opt`), with the same constraints: 200 km parking orbit and inclination ≥ 28.5°. Its total is the departure burn plus the residual correction burn.
2. **Direct, no loops, per launch date.** The same direct problem with the launch epoch fixed, every 2 days from 20 days before to 20 days after the direct optimum. Seeded from the optimum, then warm-started from the neighbouring date. This is the direct family's own T2 launch period.
3. **Direct with loops.** `sarin loops` machinery from the direct optimum's departure perigee state, 1 and 2 loops, launch 2 to 25 days before that departure, every day. The declared limits are the same as Phase 1 (inclination 28.5° to 29.0°, apogee 120,000 to 450,000 km, perigee ≥ 180 km, Moon ≥ 66,000 km). The total is the direct optimum's total plus the loop extra burn.
4. **Moon flyby with loops.** Phase 1's results (`data/loops/loops_2035.json`). The total is 3570.5 m/s plus the extra burn.
5. **Moon flyby, no loops.** The stored solution on its one date. The T1 count from Phase 0 (1.75 days) is quoted beside it, not mixed in.

## Measure

Rocket budget B is the burn a rocket can give from the parking orbit. Count, for each option, the launch days (1-day grid; 2-day grid for option 2, each point counting 2 days) whose total burn is at most B. Three budgets are declared now:

- **B1 = flyby optimum + 50 m/s.** A rocket sized for the Moon route.
- **B2 = direct optimum.** A rocket sized exactly for the best direct launch.
- **B3 = direct optimum + 50 m/s.**

Also report each option's earliest and latest usable launch date.

## Red-team checks closed here

- **Check 1 (direct with loops):** steps 3 and 4 above.
- **Check 2 (other local optima):** every Phase 1 flyby-loop date is solved again, warm-started from both neighbouring dates' solutions. The lowest feasible result is kept and every change is reported. The day-25 jump is examined in particular.
- **Check 3 (Oliveira 2017 out-of-plane limit):** for the four stored windows, the angle between the post-flyby escape asymptote and the Moon's orbit plane at the flyby. Oliveira reports flybys becoming infeasible above about 0.35 rad (20°).
- **Three loops:** a continuation run, 3 loops from 15 to 37 days early, each date warm-started from the last. Only dates 26 to 37 days early add new days.

## Pass marks

- Each T2 point meets Phase 1's feasibility tolerances.
- Extras above 60 m/s are flagged, not counted.
- Before any claim, a GMAT check of one direct-with-loops case and the costliest flyby-loop case (25 days early).

## Not done here

Double lunar swingbys and solar-gravity loops (Phases 2 and 3).

## Changes after the first run

All dated 7 December 2026.

1. **Inclination cap made relative to the source trajectory.** The best direct trajectory leaves from a 30.50° parking orbit. Phase 1's fixed 29.0° cap forced the direct loops into a plane change at perigee, costing 14 to 23 m/s even 2 days early (first run; superseded). The cap is now max(29.0°, source inclination + 0.5°, rounded to 0.1°). That is 29.0° for the Moon-flyby source (28.50°), so Phase 1's flyby results are unchanged. For the direct source it is 31.2° (30.75° + 0.5°). An earlier version of this line said 31.0°; the Fable 5.2 Phase 1b audit caught the error. Neither burn total counts the Earth-rotation help that is lost above 28.5°. This favours the direct launch slightly, by an amount not computed here.
2. **Direct optimum refined.** The fixed-date direct run found 2035-06-28 at 3678.0 m/s, below the optimiser's "best" of 3678.8 m/s on 2035-06-24 (the value behind the published 108.3 m/s saving). The direct problem is now also solved free from the best fixed date, and the lower optimum is used.
3. **Red-team check 2 done.** Every Phase 1 flyby-loop date re-solved from both neighbours changes by at most 0.01 m/s, including day 25 (30.77 m/s). See `data/loops/loops_2035_restarted.json`.
4. **Red-team check 3 done.** The post-flyby escape direction lies 7.20° (2035), 5.69° (2037), 3.46° (2039) and 3.42° (2041) from the Moon's orbit plane, all inside Oliveira's limit of about 20°. See `data/compare/out_of_plane_check.json`.
5. **GMAT check covers the direct case and the costliest dates.** The GMAT script gained a direct mode: coast 1.5 days instead of stopping at the Moon, and drop the two flyby gates. The cases are the costliest flyby-loop date (25 days early, 30.8 m/s) and two direct-with-loops dates (5 and 24 days early).
6. **Closure test tolerance.** On the 25-day flyby case (apogee on the 450,000 km ceiling), forward closure is 3.3 km at the engine's default integration tolerance (atol 1e-6) and 1.23 km at atol 1e-9 or tighter. Its departure state is therefore uncertain at the 1 km level from integration alone, and GMAT agreement is expected to be loosest there. The test now flies at atol 1e-9; its 2 km limit is unchanged.
7. **Fable 5.2 Phase 1b audit** (`phase1b_audit_fable.md`). Its findings and the responses:
    - **Direct with loops was anchored at one departure date only.** Loops are now also run in front of the direct launches on 2035-06-14 and 2035-06-08, and direct with loops is the union over anchors. Both families remain anchored lower bounds: the flyby side uses its one stored flyby.
    - **The "refined" direct optimum was a grid point**, because the optimiser cannot move the launch epoch. It is replaced by a 0.5-day fixed-epoch scan from 2035-06-24 to 2035-07-02, swept both ways from 2035-06-28 (`refine_direct_optimum`, committed).
    - **Counting.** The direct curve is now counted by interpolated length, which removes the "2 days at B2" artefact. Flyby-only days are listed. The comparison takes the direct optimum as an argument and has a unit test.
    - **Inclination bias, estimated here and not modelled.** The ascent penalty is about 1.05 × 465.1 m/s × (cos 28.5° − cos i). That is about 2 m/s at 29.0° and about 9.5 m/s at 30.75°, so the totals favour the direct launch by about 7.5 to 9.5 m/s. No conclusion depends on it.
    - **Cap sensitivity.** The inclination cap is active on most loop dates, so loop costs depend on it. A sensitivity run is still open.
