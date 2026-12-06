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

(none yet)
