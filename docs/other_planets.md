# Taking the engine beyond Mars: what Venus and Jupiter would need

Status: design note, 10 December 2026. Nothing here is implemented. Version 0.4.0 is a Mars tool, and this repository reports no result for any other planet.

The question came from a public comment: is there a notable saving from a lunar flyby when going to Venus or Jupiter? It is a fair question. It is also a reminder that the Moon has already been used for gravity assists toward other planets: ESA's Juice flew past the Moon on 19 August 2024 and past Earth about a day later (the first lunar-Earth gravity assist, "LEGA"), on its way to Venus and then Jupiter. See Dietz, Boutonnet and Budnik (2026, Ann. Geophys. 44, 1131), Schoenmaekers et al. (2014, IAC-14-C1.9.12) and Boutonnet, Langevin and Erd (2024, Space Sci. Rev. 220, 67). That Moon assist shapes an Earth return long after launch. This engine treats one lunar flyby shortly after leaving Earth orbit, on the way out. Graham et al. (2020, AAS 20-436) studied low-thrust escape from lunar gravity assists followed by a transfer to Venus; they did not compare launch energy with a direct launch.

## What already carries over

- The Moon-flyby geometry, the Lambert solver and the Earth-departure model do not depend on the target planet.
- The bundled DE442 slice already holds the Venus and Jupiter barycentres, and `ephem._CHAINS` already reads them.
- GMAT's deep-space force model already includes Venus and Jupiter point masses.

## What is hard-wired to Mars, in the order it would be changed

1. **Make the target a parameter.** `Ephem.mars` and `ephem.mars_helio` (and the `M` arrays in `core.Eph`) are called from `baseline`, `search421`, `fb`, `fb_opt`, `fd_opt`, `fullmodel`, `optimize`, `compare` and `window_width`. They become one `body(name)` call. Planet mass and radius constants (`muMa`, `RMa`) move with it, and result keys such as `mars_arrival_tdb` become planet-neutral.
2. **The baseline gate comes first and is the real obstacle.** The engine reproduces NASA's Mars handbook (Burke et al. 2010, 2026 to 2045) before any campaign counts. JPL's handbooks for Jupiter (JPL Publication 82-43, Vol. I, Part 3) cover launches 1985 to 2005 and for Venus 1991 to 2005; the DE442 slice covers 2025 to 2051. I have not found a published table inside the slice. A Venus or Jupiter gate would need earlier windows and a wider ephemeris (the engine already accepts NAIF's full `de442.bsp` through `SARIN_SPK`), and the handbooks give contour plots, so the comparison tolerance has to be set with that in mind. This is a decision for the project owner, and it should be made before any code is written.
3. **Window catalogue.** `MARS_WINDOW_CENTERS`, `OPT`, `data/cycle.json`, `data/sarin_windows.json` and `sarin windows` list Mars windows. Each planet needs its own list; the synodic periods are about 584 days (Venus), 780 days (Mars) and 399 days (Jupiter).
4. **Survey grids.** Transfer times 90 to 450 days, launch C3 up to 30 and arrival v-infinity at most 5.65 km/s (`search421`, `baseline`, `optimize`) were chosen for Mars. Textbook Hohmann values for circular coplanar orbits (a hand calculation, not an engine result):

   | Target | Departure v-infinity (km/s) | C3 (km²/s²) | LEO burn (km/s) | Transfer time (days) | Arrival v-infinity (km/s) |
   |---|---|---|---|---|---|
   | Venus | 2.50 | 6.2 | 3.50 | 146 | 2.71 |
   | Mars | 2.94 | 8.7 | 3.61 | 259 | 2.65 |
   | Jupiter | 8.79 | 77.3 | 6.30 | 997 | 5.64 |

   Jupiter needs transfer times past 1,000 days and C3 well above 77. Real Jupiter missions use extra gravity assists because a direct launch needs a very large C3, so the rocket-selection list in the web app also matters there. The arrival limit becomes a per-planet setting, or is replaced by an arrival-burn cost; which one is a design choice.
5. **Full model (T2).** The model string, the point-mass set and the arrival target change. Cruise beyond 40 days is flown as a two-body arc with the mismatch carried as a correction burn; for a 1,000-day Jupiter transfer that approximation needs its own test before the 1 m/s residual gate means the same thing.
6. **GMAT (T3).** `gmat.py` is Mars throughout: `NearMarsFM`, `MarsInertial`, the switch at `Sat.Mars.RMAG = 600000` km, the B-plane targets and the gate "Mars arrival altitude 200 to 400 km". A planet parameter is needed for the central body, radius, switch distance (Jupiter's sphere of influence is tens of millions of km) and the arrival-altitude gate.
7. **Planet-centre kernel.** GMAT's SPICE mode models planet centres; the bundled kernel sets each centre equal to its system barycentre. For Mars the offset is under 0.3 m. Venus has no moons, so it should need nothing (to confirm). For Jupiter the Galilean moons put the centre up to a few hundred km from the barycentre (my rough upper estimate is 227 km if all four align), against a B-plane tolerance of 50 km, so Jupiter needs a Jovian satellite kernel for the T3 check.
8. **Text.** `publish.py` (prior work, titles, keywords), the README, the CLI help and the web app say "Mars" in many places.
9. **Tests and protocol.** Add per-planet tests and a pre-declared protocol in `docs/protocols/` before any run, in the same form as Phase 1b, with the kill criteria written down first.

## What to expect, as a hypothesis for a T1 survey

The Moon can only turn the spacecraft's path by a limited angle, and that angle shrinks as the speed relative to the Moon grows. At a 100 km flyby altitude, the largest turn is about 26 degrees at 3 km/s, 16 degrees at 4 km/s, 8 degrees at 6 km/s and 4 degrees at 9 km/s (hand calculation from the Moon's gravitational parameter). Venus departures are similar to Mars (v-infinity about 2.5 to 3 km/s), so a saving of the same order is plausible. Jupiter departures are about three times faster, so the saving in m/s should be smaller. Neither claim is tested; a T1 survey would test both.

## Suggested order

1. Decide the baseline for each planet (item 2).
2. Venus first: shortest transfers, no moon offset, similar to Mars.
3. T1 survey only, with a protocol written before the run.
4. Jupiter after that, with the changes in items 4 to 7.
