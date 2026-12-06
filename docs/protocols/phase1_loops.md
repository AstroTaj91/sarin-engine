# Protocol: launch period and phasing loops (Phases 0 and 1)

Committed on 6 December 2026, before any phasing-loop run. Changes after the first run are listed at the end with their reason.

## Question

Lunar-flyby Mars departures in the 2035 to 2041 windows can only launch on a few days, because the Moon has to be in the right place. Phasing loops, as flown by STEREO (2006) and TESS (2018) and published for BepiColombo (Campagnola, Jehn & Corral 2004, AAS 04-130), decouple launch from flyby. How many launch days does the 2035 Sarin-window trajectory gain, and at what extra burn?

## Status of the question

This is routine mission design. A prior-art audit by Claude Fable 5.2 (`phase1_prior_art_audit_fable.md`) found:

- The technique, and launch-period measurement at a Δv threshold, are published (BepiColombo, STEREO, Geotail, Casalino & Lantoine 2020).
- The specific numbers for the 2035 to 2041 Mars windows have not been published.

Results are a data product, not a discovery. Impact is capped at 4 out of 10.

## Phase 0: launch period (T1)

- Source: the T1 survey grid (`sarin survey`). Its grids are unchanged.
- Direct: the departure burn on each launch date, every 0.5 day.
- Moon flyby: launch date = flyby date − coast time from the parking orbit. Binned to 0.25 day, keeping the cheapest burn in each bin.
- Rocket budget = the window's best direct-launch burn + margin, with margins of 0, 25, 50 and 100 m/s. The launch period is the total days whose burn fits the budget. A second measure counts days within 50 m/s of each family's own minimum.
- Reported as T1, a lead.

## Phase 1: phasing loops (T2)

- Start from a stored T2/T3 solution: the 2035 Sarin-window perigee departure state (`sarin_windows.json`). Everything from that perigee onward is unchanged.
- Model: Sun, Earth and Moon point masses, JPL DE442 (SPICE), and the engine's own integrator (DOP853, rtol 1e-11).
- Unknowns: the velocity before the departure burn (3 components), and one along-track trim at each loop apogee.
- Backward shooting from the departure perigee through N loops to the launch perigee.
- Equality constraints: launch perigee radius = 200 km parking orbit (tolerance 0.1 km); launch epoch = the chosen date (tolerance 60 s).
- Inequality constraints:
    - launch inclination ≥ 28.5°
    - every intermediate perigee ≥ 180 km altitude
    - every apogee radius between 120,000 and 450,000 km (450,000 km covers STEREO's 414,000 to 444,000 km apogee radii)
    - Moon distance ≥ 66,000 km throughout the loops, so they stay outside the Moon's sphere of influence
- Objective: burn into the first loop + |apogee trims| + departure burn at the last perigee.
- Reported metric: extra Δv = objective − the stored solution's single departure burn.
- Launch dates: every 1 day, from 1 day before the stored departure back to 3 loops at the longest period. Each date uses the fewest loops (1, 2 or 3) whose Kepler period fits the apogee range.
- Optimiser: SLSQP, seeded by a 1-D root find on loop speed for the launch epoch. One restart if the first solve is not feasible.

### Pass marks, declared now

- T2 for a launch date: every constraint above holds within tolerance.
- Plausibility against flown missions: extra Δv over a range of dates should be within the 0 to 60 m/s span of STEREO and TESS deterministic trims (STEREO about 10 to 40 m/s, TESS 0.4 to 53 m/s). Values far outside this range are investigated, not reported.
- Headline: the number of launch days with extra Δv ≤ 50 m/s, compared with the single-flyby launch period from Phase 0.

### Red-team checks before any write-up

1. Loops also widen a direct launch's period. Whether the Moon helps is still decided by the budget comparison, not by the loop count.
2. Look for a different local optimum by restarting from neighbouring dates' solutions.
3. Read the Oliveira (2017) out-of-plane limit against 2035 to 2041.
4. Re-fly a representative case in GMAT (Phase 4) before calling anything T3.

## Not done in this phase

- STEREO and TESS benchmarks: their dates fall outside the shipped DE442 slice (2025 to 2051). They are queued for a DE421-mode benchmark run.
- Double lunar swingbys (Phase 2) and solar-gravity loops (Phase 3).

## Changes after the first run

All dated 6 December 2026. Each is listed with its reason.

1. **Apogee ceiling raised from 400,000 to 450,000 km**, before any loop run, to cover STEREO's apogee radii of 414,000 to 444,000 km (from the Fable prior-art audit).
2. **Solver settings.** SLSQP `ftol` loosened from 1e-10 to 1e-8, and each solve capped at 900 evaluations. The first sweep stalled for over 5 minutes on one two-loop date. A solve that hits the cap is reported as not converged, not as feasible. Launch dates after the first for each loop count are warm-started from the previous feasible solution.
3. **Launch inclination capped at 29.0°.** The Fable 5.2 code audit (`phase0_1_code_audit_fable.md`, major finding 1) showed that with no upper bound, long loops drift to 35 to 39°. That costs roughly 33 to 49 m/s of Earth-rotation help, which the burn total does not show. The stored single burn is at 28.5°. Results before this change are superseded.
4. **Reporting.**
    - The headline count (launch days with extra Δv ≤ 50 m/s) is now computed.
    - Extra Δv above 60 m/s is flagged for investigation, not reported.
    - The baseline is stated: loop extras are measured from the stored T2 single-flyby burn, so the matching Phase 0 figure is `own_minimum_plus_50.moon`, not the "+50 m/s over direct" row (audit major finding 2).
5. **Phase 0.** Interpolated widths were added beside the grid counts (audit minor finding 7). The JSON output now states two limits: the survey's launch-energy step of about 45 m/s, and that powered-flyby burns are counted in the budget (audit major findings 3 and 4).
6. **Moon-distance sampling** went from 400 to 2,000 points per arc (audit minor finding 8).
8. **Apogee trims gained an orbit-normal component** (GMAT VNB: V and N). With the 29° cap, along-track-only trims forced every plane correction into the perigee burn, which is expensive. One loop launched 12 days early cost 258 m/s extra; with the normal component it costs 10.7 m/s. Out-of-plane trims at apogee are how flown missions correct the plane. The protocol's own words, "one along-track trim at each loop apogee", described a narrower model than flight practice, so this is a correction, not tuning to a result. All sweep results are from this version.
9. **Trim frame bug fixed, found by GMAT.** Trims were undone using velocity and orbit-normal directions from the post-burn state. GMAT's VNB burn uses the pre-burn state, and an orbit-normal component turns the velocity, so the two differ. At apogee speeds of about 0.3 km/s, a 3 m/s normal trim turns the velocity by nearly 1°. That is enough to miss the departure perigee by 2.7 km and 4 s, and the Mars correction rose to 40 m/s. The pre-burn velocity is now solved exactly (`pre_burn_velocity`). The closure test flies every stored case in the pre-burn frame and failed on the old cases, as it should.
10. **Sweep split for run time.** Three-loop solves take 5 to 7 minutes each. Sweep A covers 1 and 2 loops, every day, 1 to 25 days early. Sweep B covers 3 loops, every 3 days, 26 to 37 days early.
11. **Results red team by Claude Fable 5.2** (`phase1_results_redteam_fable.md`). Wording was corrected to "2 to 25 days" and the split burn is now disclosed. Red-team checks 1 to 3 above have not been run; they stay open.
12. **New test:** a forward-closure test flies a stored loop case forward and must reach the departure state within 2 km and 2 m/s (audit minor finding 10).
