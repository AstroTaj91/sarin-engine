# Earth-orbit plane changes with one lunar flyby: results (3 December 2026)

Protocol: `PROTOCOL.md` (declared before the DE442 runs). Every number below is copied from the JSON
files in this folder (`<case>.json`, `gmat_t3_summary.json`, `method_check/`).

Credit: the question (is a lunar gravity assist cheaper than a Hohmann or bi-elliptic transfer with
the plane change done by burns, for geostationary and retrograde final orbits?) is the subject of
Jah, Potterveld, Rustick & Madler (1999), AAS 99-107. We could not read that paper (paid
proceedings), so its tables are not compared here; its stated conclusion is.

This is a reproduction of known results, not a discovery. The technique flew on AsiaSat-3/HGS-1
(1998) and is well studied.

## Model

Earth, Moon and Sun point masses; JPL DE442 through SPICE. Two impulses: tangential translunar burn
from a circular LEO, one lunar flyby (at least 100 km), one burn at the first Earth perigee onto a
circular orbit of radius 42,164.17 km in the J2000 equatorial plane (prograde for GEO, retrograde for
retro-GEO). Optimised with SLSQP over departure epoch, LEO node, argument of latitude and burn size;
6 to 8 starts from two Moon equator crossings (3 and 16 January 2028); the cheapest feasible solution
is reported. Local optimiser: other optima exist (the files list every feasible total found).

## Results (T3: all reproduced in NASA's open source GMAT R2026a)

| Case | LEO | TLI (m/s) | Insertion (m/s) | Total (m/s) | Hohmann, optimal split | Best bi-elliptic (apogee ≤ 400,000 km) | Bi-parabolic limit | Saving vs best direct | Perilune alt (km) | Trip (days) |
|---|---|---|---|---|---|---|---|---|---|---|
| GEO-28.5 | 185 km, 28.5° | 3135.0 | 1084.3 | 4219.3 | 4272.4 | 4274.8 | 4501.6 | 53.1 | 6,785 | 7.74 |
| GEO-50 | 250 km, 50.0° | 3118.2 | 1087.2 | 4205.5 | 4786.3 | 4530.3 | 4485.7 | 324.8 | 5,973 | 7.69 |
| GEO-51.6 | 200 km, 51.6° | 3130.7 | 1087.8 | 4218.6 | 4845.7 | 4547.8 | 4497.9 | 329.2 | 5,865 | 7.68 |
| GEO-80 | 300 km, 80.0° | 3105.1 | 1101.1 | 4206.3 | 5602.2 | 4611.2 | 4473.7 | 405.0 | 4,082 | 7.50 |
| RGEO-28.5 | 167 km, 28.5° → 180° | 3210.7 | 1045.5 | 4256.2 | 6999.6 | 4803.6 | 4506.0 | 547.4 | 631 | 7.48 |

Departures 11 to 14 January 2028, flybys on 16 January 2028 (Moon near the equator).

## Pre-declared tests

1. **Planar three-body method check (He, Ma & Li 2021).** At their 1.76 TU: 4.2657 km/s vs their
   4.2509 km/s (+14.8 m/s, +0.35%); perilune 590.7 km, inside their 552.6 to 621.9 km. Residual
   unexplained (their constants table could not be read; standard constant choices move our total
   by under 0.2 m/s).
2. **Benchmarks, within 50 m/s on each burn:**
   - GEO-50 vs Graziani (3109 + 1123): +9.2 and −35.8 m/s. PASS.
   - GEO-51.6 vs Ocampo (3106 + 1140): +24.7 and −52.2 m/s. **Narrow FAIL** on the insertion burn
     (ours is 52 m/s cheaper; totals differ by 27 m/s). Likely causes, not tested: different epoch
     (Circi's seasonal spread for a similar case is 48 m/s), a single-impulse insertion vs a staged
     one, and point-mass vs higher-fidelity force models.
   - GEO-80 vs Choi et al. 2021 (TLI 3102 to 3115, insertion 1087 to 1165): both inside. PASS.
   - RGEO-28.5 has no inclined benchmark; its total is 5.3 m/s above He, Ma & Li's planar optimum
     from an equatorial LEO, so the 28.5° start costs almost nothing extra.
3. **Jah et al.'s conclusion** (LGA cheaper than Hohmann and bi-elliptic): holds in all five cases.
   GEO-28.5 is marginal (53 m/s), consistent with Graziani's finding that the LGA pays off above about
   25.9° latitude. The LGA is also 250 to 282 m/s cheaper than the theoretical bi-parabolic limit
   (an infinitely distant apogee, where the plane change itself is free) in every case.
4. **GMAT (T3), no correction burn:** all five pass all gates.

| Case | Perilune time | Perilune alt | Perigee radius | Final inclination | Insertion burn |
|---|---|---|---|---|---|
| GEO-28.5 | 0.050 s | 33 m | 0.095 km | 0.0004° | 0.002 m/s |
| GEO-50 | 0.045 s | 35 m | 0.005 km | 0.0004° | 0.001 m/s |
| GEO-51.6 | 0.044 s | 36 m | 0.013 km | 0.0004° | 0.000 m/s |
| GEO-80 | 0.039 s | 35 m | 0.145 km | 0.0006° | 0.001 m/s |
| RGEO-28.5 | 0.016 s | 16 m | 1.559 km | 0.0029° | 0.027 m/s |

Not gated, reported for completeness: GMAT reaches the return perigee 0.63 to 0.65 s later than the
engine for the GEO cases and 1.2 s earlier for the retrograde case (an along-track difference of a few
kilometres after a 3 to 4 day coast from the flyby; radius, inclination and burn agree as above).

## Limits

- Point-mass Earth (no J2), no drag or solar pressure; the published benchmarks used richer models.
- "Equatorial" means the J2000 mean equator, not the true equator of date (they differ by about
  0.15° in 2028); a real GEO insertion would target the equator of date.
- One epoch per case (January 2028); seasonal variation is not mapped.
- Local optimisation from a handful of starts; cheaper solutions may exist.
