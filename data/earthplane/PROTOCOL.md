# Earth-orbit plane changes with one lunar flyby: protocol

Declared on 3 December 2026, before any real-ephemeris (DE442) case was run. The planar three-body
method check (below, item 1) had already been run when this file was written; its numbers are
recorded here as they came out, not as a pre-declared test.

## Why this exists

Moriba Jah pointed us to Jah, Potterveld, Rustick & Madler (1999), "Use of Lunar Gravity Assists for
Earth Orbit Plane Changes, Part I", AAS 99-107, Advances in the Astronautical Sciences 102, 95-107.
Its abstract says a lunar gravity assist (LGA) can be cheaper than a Hohmann transfer with a combined
plane change for geostationary and retrograde final orbits. The full paper is in paid proceedings
(Univelt) and we could not read it, so we cannot compare against its tables. What we test here is
its stated conclusion, against the open papers that print numbers for the same problem.

This is a reproduction of known results, labelled that way. It is not a discovery. The technique
has flown (AsiaSat-3/HGS-1, 1998) and is patented and well studied.

## Cases (real ephemeris: JPL DE442 through SPICE; Earth, Moon and Sun point masses)

Two impulses: a tangential translunar burn from a circular LEO, one lunar flyby, and one burn at the
first Earth perigee after the flyby that puts the spacecraft on the circular target orbit (perigee
radius 42,164.17 km). Free variables: departure epoch, LEO node, LEO argument of latitude at the burn,
and burn size. Constraints: perigee radius = 42,164.17 km, final inclination = target, perilune
altitude >= 100 km.

| Case | LEO | Target | Open benchmark it is compared with |
|---|---|---|---|
| GEO-28.5 | 185 km, 28.5 deg | GEO (0 deg) | Graziani et al.: LGA pays off only above about 25.9 deg latitude, so the saving here should be small |
| GEO-50 | 250 km, 50.0 deg | GEO | Graziani: 3109 + 1123 m/s; Circi: 3104-3109 + 1104-1152 m/s (seasonal) |
| GEO-51.6 | 200 km, 51.6 deg | GEO | Ocampo (AsiaSat-3/HGS-1 study): 3106 + 1140 m/s |
| GEO-80 | 300 km, 80.0 deg | GEO | Choi et al. 2021 (Naro): 3102-3115 + 1087-1165 m/s |
| RGEO-28.5 | 167 km, 28.5 deg | retrograde GEO (180 deg) | He, Ma & Li 2021 planar optimum 4.2509 km/s (from an equatorial LEO) |

Benchmark numbers are as tabulated in Choi et al. 2021 (Table 6, after their own compensation for
different LEO altitudes) and in He, Ma & Li 2021. Those studies used higher-fidelity force models
(Earth harmonics, lunar harmonics, drag, solar pressure) and, for Choi and Circi, phasing loops and
multi-burn GEO insertions, so identical numbers are not expected.

## Pre-declared tests

1. **Method check, planar three-body (already run):** reproduce He, Ma & Li 2021. Result: total
   4.2657 km/s at their 1.76 TU vs their 4.2509 km/s (+14.8 m/s, +0.35%); perilune 590.7 km, inside
   their 552.6-621.9 km. Our own minimum is 4.2651 km/s at 1.83 TU; the family is flat (0.6 m/s between
   1.76 and 1.83 TU). Changing Earth-Moon constants moves the total by under 0.2 m/s. The 15 m/s
   residual is unexplained (their Table 1 constants could not be read).
2. **Benchmark agreement (real ephemeris):** for GEO-50, GEO-51.6 and GEO-80, translunar burn plus GEO
   insertion within 50 m/s of the published values for the matching case. Failing this does not stop
   the work but must be reported.
3. **Jah et al.'s conclusion:** for every case, the LGA total is below (a) a Hohmann transfer with the
   plane change split optimally between its two burns and (b) the best bi-elliptic transfer with the
   plane change at its far apogee (apogee up to 400,000 km; for 180 deg the bi-parabolic limit is
   also given). GEO-28.5 is expected to be the marginal case.
4. **GMAT (T3):** NASA's open source GMAT R2026a, SPICE mode on the same DE442 kernel, same point
   masses, flies each optimised trajectory from the state just after the translunar burn. Gates:
   perilune time within 1 s, perilune altitude within 1 km, perigee radius within 5 km, final
   inclination within 0.05 deg, insertion burn within 1 m/s. No correction burn is allowed.
