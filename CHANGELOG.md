# Changelog

## Unreleased: launch period and phasing loops (branch feat/launch-period-and-phasing-loops)

**New: `sarin window-width <year>`** (Phase 0, trust level T1). The launch period is the number of launch days whose departure burn fits a rocket budget (the window's best direct burn plus 0, 25, 50 or 100 m/s), for the best direct launch and the best single lunar flyby. Interpolated lengths are reported beside the grid counts. Days within 50 m/s of each family's own best, from `data/launch_period/`:

| Window | Direct | One Moon flyby |
|---|---|---|
| 2035 | 30.5 | 1.75 |
| 2037 | 37.0 | 2.5 |
| 2039 | 34.0 | 4.25 |
| 2041 | 25.5 | 2.0 |

**New: `sarin loops <year>`** (Phase 1, trust level T2). Phasing loops in front of a stored lunar-flyby trajectory, by backward shooting in the Sun-Earth-Moon model (DE442):

- along-track and orbit-normal trims at each apogee
- launch inclination 28.5° to 29.0°
- apogee 120,000 to 450,000 km
- Moon kept at least 66,000 km away during the loops

For 2035 (`data/loops/loops_2035.json`), all 24 launch dates on a 1-day grid from 2 to 25 days before the stored 2035-06-25 departure are feasible with 1 or 2 loops. The extra burn has a median of 7.1 m/s and a maximum of 30.8 m/s. Day 1 was not tried, because the shortest allowed loop lasts 1.83 days. These are point solutions at one fixed launch time of day. Compare them with the T1 single-flyby figure of 1.75 days (Phase 0). Three loops (26 to 37 days early) did not converge and are not reported.

Caveats:

- **Split burn.** 425 to 620 m/s of the departure burn moves to the last perigee, 2 to 25 days after launch. That needs a restartable upper stage or the spacecraft's own engine. The "extra burn" counts impulsive totals only.
- **Results on the declared limits.** 18 of 24 dates sit on the 29.0° inclination cap, and 10 of the 2-loop dates sit on the 180 km intermediate-perigee floor (drag is not modelled). The day-25 point sits on the 450,000 km apogee ceiling; its jump from 17.7 to 30.8 m/s may be a poor local optimum.
- **Fairness to direct launches.** Loops would widen a direct launch's period too. That comparison has not been run (protocol red-team check 1), nor have the neighbour restarts (check 2) or the Oliveira out-of-plane check (check 3).
- **Not modelled:** finite burns, Earth oblateness over weeks of loops, repeated radiation-belt passes, navigation errors, and the launch site's node and time-of-day constraints.
- **Survey grid.** The Phase 0 launch-energy step (about 45 m/s) is close to the 50 m/s threshold.

### Phase 1b: direct launch vs Moon flyby, each with and without loops (2035, T2)

Pre-declared in `docs/protocols/phase1b_direct_loops.md`, which also holds the change log. Saved outputs are in `data/compare/` and the figure is `docs/figures/launch_options_2035.png`.

**Direct optimum.** 3676.9 m/s on 2035-06-27, from a 0.5-day fixed-epoch scan; the optimiser cannot move the launch epoch on its own. The Moon flyby saves **106.4 m/s**. The published 108.3 m/s came from a direct local optimum about 2 m/s higher. Neighbouring direct solutions differ by 1 to 2 m/s, so the saving is about 106 to 108 m/s.

**Launch dates within each rocket budget:**

| Rocket budget | Direct | Direct with loops | Moon flyby | Moon flyby with loops | Any option |
|---|---|---|---|---|---|
| Moon-sized: flyby + 50 (3620.5 m/s) | 0 | 0 | 1 | 25 (05-31 to 06-25) | 25 |
| Direct-sized: direct optimum (3676.9 m/s) | 0 (one instant) | 0 | 1 | 25 | 25 |
| Direct + 50 m/s (3726.9 m/s) | 30.2 days (06-08 to 07-07) | 25 (05-25 to 06-28) | 1 | 25 | 39 |

At the largest budget only 4 days are reachable solely through the Moon (05-31 to 06-03). The Moon's value is its roughly 106 m/s saving. Loops turn that saving into about 25 launch days for a rocket too small for any direct launch. With 50 m/s spare over the direct optimum, direct launches already give 30 to 35 days.

**Checks:**

- Every flyby-loop date re-solved from both neighbours changes by at most 0.01 m/s.
- The escape direction is 3.4° to 7.2° from the Moon's orbit plane in all four windows, inside Oliveira's limit of about 20°.
- Three loops converge 15 to 25 days early, often cheaper than two loops. From 26 days early they do not converge.

**GMAT:**

- Direct with loops: both cases pass every gate (Mars correction 2.7 m/s).
- Flyby with loops: of four cases (launch 2, 9, 13 and 25 days early), only the 2-day case passes. The others fail only the flyby-altitude gate: GMAT is off by 1.45, 1.61 and 9.17 km against a 1 km tolerance, with Mars corrections of 3.0 to 5.1 m/s.
- The flyby route is far more sensitive than the direct route, as Martin Ozimek warned. In operations it would need retargeting of the departure burn.

**Caveats:**

- Both families are lower bounds: one stored flyby, and two direct anchors.
- T2 only, one window.
- Impulsive burns; the split burn needs a restartable stage.
- Earth-rotation help is not counted. That favours direct by an estimated 7.5 to 9.5 m/s and changes no conclusion.
- The inclination cap binds on most loop dates; a sensitivity run is open.
- Audited by Claude Fable 5.2 (`docs/protocols/phase1b_audit_fable.md`).

**New: GMAT check of loop cases** (`sarin loops <year> --gmat`, `loops-gmat` workflow). Three cases were checked (launch days 2, 9 and 13 early, extras 1.5 to 5.7 m/s; the costlier dates are untested). One passes every gate (T3). The other two pass every gate except flyby altitude: 125.14 and 125.30 km in GMAT against 123.69 km in the engine, outside the 1 km gate. In all three, GMAT reaches the departure perigee within 0.07 s, 1 m and 0.1 mm/s, and the Mars correction is 2.5 to 3.0 m/s. The flyby gate is kept, so these two are T2, not T3.

**Audits by Claude Fable 5.2**, both in `docs/protocols/`:

- The prior-art audit found the technique published (BepiColombo, AAS 04-130, 2004; STEREO; TESS; Casalino & Lantoine 2020). These numbers are a data product, not a discovery.
- The code audit led to the 29° inclination cap, the stated baselines, interpolated widths and the closure test.
- The GMAT check itself found a trim-frame bug, now fixed. See the protocol's change log.
- A results red team led to these caveats.

### Phase 1c: direct launches with loops, 3 to 6 loops, tilt limit (2035, T2; edge cases T3)

Pre-declared in `docs/protocols/phase1c_direct_window_3loops_tilt.md`, with a change log of seven items. Long solves ran as 20 continuation chains on GitHub Actions (`.github/workflows/phase1c-batch*.yml`, `tools/phase1c_chain.py`), and each chain's JSON is in `data/phase1c/actions/`. The summary is `data/phase1c/phase1c_summary.json` (`tools/phase1c_analyse.py`) and the figure is `docs/figures/phase1c_launch_windows_2035.png`. The final wording follows the Fable 5.2 check in `docs/protocols/phase1c_final_check_fable.md`.

**Counting is stricter than Phase 1b.** A window is an unbroken run of in-budget launch dates, and a date whose only solve failed, or cost more than 60 m/s extra, breaks it. Early edges are lower bounds, because many solves near them stopped at the solver's evaluation limit.

**Unbroken launch days by rocket budget:**

| Rocket budget | Direct | Direct with loops | Moon flyby with loops | Either route |
|---|---|---|---|---|
| Sized for the Moon route (3620.5 m/s) | 0 | 0 | at least 25 (30 May to 23 Jun) | 25 |
| Best direct launch (3676.9 m/s) | 1 (the optimum, 27 Jun) | 1 | at least 25 | 25 |
| Best direct + 50 m/s (3726.9 m/s) | 30 (8 Jun to 7 Jul) | at least 36 (2 Jun to 7 Jul) | at least 25 | 40 (29 May to 7 Jul); 39 with up to 3 loops |

Notes on the table:

- **30 May.** The Moon route's 30 May comes from a half-day step (launch at 20:01, 25.5 days early, 35.0 m/s extra). On the daily grid the window is 24 days.
- **1 June is unresolved, not shown to be infeasible.** At best direct + 50 m/s, direct-with-loops solutions exist every other day back to 27 May, and on 25 May. Only the 27.5 June departure was tried on 1 June, and its solves stopped at the evaluation limit, near feasible.
- **Larger budgets are not reported,** because the data runs out there (audit finding 2).

**Loop count.** 4 and 5 loops widen neither route's combined window. They do add 29 May to the either-route window and 6 days to the 22 June departure's own window (17 days with up to 3 loops, 23 with 4 and 5). Against 3 loops they save under 2 m/s. At 20 to 23 days early on the Moon route, the extra is 5.2 to 7.8 m/s with 4 loops, 6.2 to 8.4 with 3 and 14.9 to 16.3 with 2.

The Moon route's last counted date for each loop count:

- 3 loops: 25.5 days early
- 4 loops: 25 days early
- 5 loops: 24 days early; the 25-day solve stopped at the evaluation limit near feasible, so this limit is the solver's
- 6 loops: two cold starts (28 and 29 days early), neither converged
- The 4-loop "solution" 26 days early (9,700 m/s) is spurious and excluded.

**Launches around 31 May to 3 June send the loops near the Moon.** For every departure and loop count, launches on these dates pass within about 240,000 km of the Moon, and the extra burn climbs to 25 to 50 m/s. It is a calendar effect, not a fixed lead time. It is not a hard limit either: the 18 June departure with 3 loops converges again on 29 and 27 May (41.5 and 30.3 m/s).

**No single best direct departure.**

- **22 June** (3679.8 m/s, 2.9 m/s above the optimum) covers 29 May to 20 June at best direct + 50 m/s, solved every other day. It needs 4 or 5 loops for its earliest dates.
- **27/28 June.** The 27.5 June optimum and the 28 June departure are 12 hours and 1.1 m/s apart. Together they cover 3 to 26 June daily, with 1 to 4 loops.
- Each gives 23 to 24 days. Which one ranks first depends on how the days are counted.

**Tilt limit.** The net cost counts the lost Earth-rotation help: 1.05 × 465.1 m/s × (cos 28.5° − cos i).

- **Moon route:** the 29.0° cap is within 0.84 m/s of the best tested cap on every sampled date.
- **Direct with loops:** the best cap is 29.5° to 30.4°, 0.5 to 5.3 m/s better in net than the 31.2° used. At 24 days early, 29.5° is the lowest cap that converged.
- **Caveats:** the in-space extra itself is higher at lower caps, and the budgets above are in-space. At half the exchange rate the net gain falls to 0.1 to 1.6 m/s. Whether a different cap would change any launch-day count was not tested.

**GMAT R2026a (T3)** on the earliest new dates (`loops-gmat` run 47761294883, results in `data/phase1c/gmat_phase1c_results.txt`):

- **Direct with loops:** all 3 cases pass every gate, with Mars corrections of 3.0 to 3.3 m/s. The cases are 29 May with 4 loops and 2 June with 5 (22 June departure), and 27 May with 3 loops (18 June departure).
- **Moon route** (30 May with 3 loops, 31 May with 4, 1 June with 5): GMAT reproduces the loops to within 0.17 s and 1 m at the departure perigee. All three missed only the 1 km flyby-altitude gate, by 4.0 to 5.0 km. Phase 1d traced this to the GMAT check script, which applied the burn 2 to 13 km early; with that fixed, all of them pass.

Not yet checked in GMAT:

- the counted row closest to the Moon (128,000 km)
- the counted rows that stopped at the evaluation limit
- the isolated 25 May date
- a trim-error case

**Audits by Claude Fable 5.2:** `phase1c_audit_fable.md` found two blockers, both acted on: unequal loop counts, and budgets past where the data runs out. `phase1c_final_check_fable.md` led to the wording here. Still open:

- the solver's evaluation-budget fallback, which now sets most early edges
- the 27.5 and 28 June anchor split

### Phase 1d: 2037, 2039 and 2041 (T2; edge cases T3)

Pre-declared in `docs/protocols/phase1d_windows_2037_2041.md`. The runs used GitHub Actions (`phase1d-batch.yml`, `tools/loop_chain.py`, `tools/phase1d_direct.py`), the analysis is `tools/phase1d_analyse.py` (writing `data/phase1d/phase1d_summary.json`), and the counting is the same as Phase 1c. Failed direct dates break windows. The flyby totals include their own correction burn. Final check: `docs/protocols/phase1d_final_check_fable.md` (Claude Fable 5.2).

**Unbroken launch days by window:**

| Window | Budget | Direct | Direct + loops | Moon + loops | Either |
|---|---|---|---|---|---|
| 2037 (saving 67.8 m/s) | Moon-route size (3854.8) | 0 | 0 | 23 | 23 |
| | Best direct (3872.5) | 1 | 1 | 24 | 24 |
| | Best direct + 50 (3922.5) | 15 | at least 30 | 24 | 45 |
| 2039 (saving 81.5 m/s) | Moon-route size (3731.4) | 0 | 0 | 23 | 23 |
| | Best direct (3762.9) | 1 | 1 | 24 | 24 |
| | Best direct + 50 (3812.9) | 27 | 39 (35 with up to 3 loops) | 24 | 39 |
| 2041 | see the inclination note below | | | | |

Notes on the table:

- **What the direct numbers mean.** The 2037 direct count is 15 because a failed solve on 4 September breaks the window. The 2037 direct-with-loops figure uses only the 1- and 3-loop chains.
- **What was cut off.** Two 2037 direct chains (2 and 4 loops) and the 2041 direct 4-loop chain were force-cancelled with no data. Two 4-loop Moon-route chains (2037, 2039) were cut off. Early edges are lower bounds.
- **What holds from 2035.** On a rocket sized for the Moon route, which is below the best direct launch, only the Moon route with loops flies, for 23 days in a row. With 50 m/s spare over direct, direct with loops gives at least 30 days (2037) and 35 to 39 (2039), against the Moon route's 24.

**2041 is withdrawn as a Moon-route result.** The stored 2041 Sarin-window solution leaves from a 91.6° parking orbit. The direct optimum uses 28.9°. Its in-orbit saving (102.8 m/s) ignores the cost of reaching that orbit from a 28.5° launch site: about 442 m/s more (1.05 × 465.1 m/s × (cos 28.5° − cos i)). Counting that, the 2041 flyby is about 340 m/s worse than direct.

The published preprint's 2041 check only required an inclination of at least 28.5°, so 91.6° passed. Whether a 2041 saving exists near 28.5° is not known until the flyby is re-optimised with an upper inclination limit. The 2041 direct results (22 or 21 days direct, 28 with loops at best direct + 50 m/s) stand.

**GMAT: all 18 loop cases pass with the engine's own burns** (run 47818814035, `data/gmat_loops_all_cases_results.txt`). These cover 2035, 2037, 2039 and 2041, the Moon route and direct, with 1 to 5 loops.

**Correction to Phase 1c.** The Moon-route flyby-altitude misses reported in Phase 1c, and found again in 2037 and 2039, came from the GMAT check script. It applied the departure burn at the last perigee, 0.02° to 0.11° of true anomaly (2 to 13 km) before the engine's burn point. They were not a model difference, and they were not the sensitivity Martin Ozimek warned about. The script now coasts to the engine's burn point (`docs/protocols/gmat_moon_route_gate_miss.md`). An earlier version of that note blamed turned apsides and used a re-aimed burn computed by the engine; both are withdrawn.

**Fixes:**

- A direct fixed-date solve that runs off the ephemeris now counts as a failed date instead of stopping the scan.
- The lunar flyby time is found to well under a second in the GMAT diagnostics.

**Unchanged:** the published Sarin-window results. `sarin verify 2035` still passes every gate.

## 0.4.0 (3 December 2026)

**New: Earth-orbit plane changes with one lunar flyby** (`sarin plane-change`)
- Two-impulse transfers from a circular low Earth orbit, through one lunar flyby, to a circular geostationary or retrograde geostationary orbit, optimised on DE442 (Earth, Moon, Sun point masses) over departure epoch, orbit node, burn point and burn size. Analytic baselines: Hohmann with the plane change split optimally between its burns, bi-elliptic with apogee up to 400,000 km, and the bi-parabolic limit.
- The question comes from Jah, Potterveld, Rustick & Madler (1999), "Use of Lunar Gravity Assists for Earth Orbit Plane Changes, Part I", AAS 99-107, pointed out to us by Moriba Jah. Its conclusion (lunar gravity assist cheaper than Hohmann and bi-elliptic for GEO and retrograde final orbits) holds in all five cases we ran; we could not read its tables.
- Protocol committed before the DE442 runs (`data/earthplane/PROTOCOL.md`); results in `data/earthplane/RESULTS.md`.
- Method check: a planar three-body solver (`cr3bp.py`) reproduces He, Ma & Li (2021) to 14.8 m/s (4.2657 vs 4.2509 km/s), perilune inside their range; residual unexplained.
- Benchmarks (Choi et al. 2021, Table 6): 50° and 80° cases within tolerance; the 51.6° insertion burn is 52 m/s below Ocampo's, a narrow miss of the pre-declared 50 m/s.
- T3: new `earthplane-gmat` workflow re-flies every case in GMAT R2026a (SPICE mode, no correction burn). All five pass: perilune time 0.05 s, perilune altitude 36 m, perigee radius 1.6 km, inclination 0.003°, insertion burn 0.03 m/s.

## Unreleased (before 0.4.0)

**Corrections to the 0.3.0 notes below (2 December 2026)**
- The 2035 full model on DE442 has two neighbouring optima, and which one the optimiser reaches depends on the machine. One is the published trajectory (108.3 m/s, flyby 124 km, Mars arrival 5 January 2036); the other saves 109.1 m/s (flyby 116 km, arrival 11 January 2036). On GitHub's runners, identical code reached 108.3 m/s in seven of nine pipeline runs on 1 December and 109.1 m/s in two; a cloud workstation reached 109.1 m/s on 1 and 2 December. Both pass every T2 check and every GMAT gate. The 0.3.0 notes below describe only the 109.1 m/s solution, and "same as locally" was true for one run, not in general. Report this window's saving as 108 to 109 m/s.
- Both tool problems listed under "Fixed" were already known to their maintainers: the jplephem padding problem has an open fix (python-jplephem pull request 69), and the GMAT error-file problem is GMAT ticket GMT-8345 (open since April 2025). The workarounds here stand.
- Software paper version 2 (describes this release): see `paper/`.

**Software paper version 3 (3 December 2026)**
- Related work now credits Luna 3 (1959) and Lidov and Teslenko (Astronomy Letters 1994 and 1995) on using lunar gravity for flights to near-Earth asteroids and comets, and notes that lunar-flyby window studies are routine agency work. Prompted by public comments from Aaron Rosengren and Moriba Jah. No code or results changed.

## 0.3.0 (December 2026)

**Planet positions now come from JPL's DE442 SPICE kernel, in every stage**
- The T1 survey, the T2 full model, the browser lab and the T3 GMAT check all read the Sun, Earth, Moon and planets from JPL's DE442 planetary ephemeris, as a SPICE SPK kernel from NASA's Navigation and Ancillary Information Facility (NAIF). GMAT runs in SPICE mode on the same file, so all three trust levels fly through identical planet positions. Before this release the engine used DE421 through the `de421` Python package, and the T3 scripts used GMAT's own DE421 file.
- `data/kernels/de442_2025_2051.bsp` is the 2025 to 2051 slice of NAIF's `de442.bsp`. It was cut only after the full file's MD5 matched the value NAIF publishes (446656322267e7b819a26cb08a0d8718), and every segment was read back with NAIF's CSPICE toolkit and compared with the full file (difference 0 mm). `tools/make_kernels.py` rebuilds and audits it; `de442_provenance.json` records every hash.
- `data/kernels/planet_centers_2025_2051.bsp` places the centres of Mars and the outer planets at their system barycentres, because DE files contain only barycentres and GMAT's SPICE mode models planet centres. For Mars the real offset is under 0.3 m.
- `SARIN_EPHEMERIS=de421` reproduces v0.2.0 and the Sarin window paper exactly. `SARIN_SPK=/path/to/kernel.bsp` uses any other SPK kernel.

**Fixed**
- jplephem's slicing tool left the kernel's last 1024-byte record short, which CSPICE (and therefore GMAT) rejects with SPICE(DAFBEGGTEND). The build script pads it; a test now reads every segment through CSPICE.
- The GMAT check compared flyby altitudes computed with two different Moon radii (GMAT 1738.2 km, engine 1737.4 km), adding a constant 0.80 km to every comparison since v0.1. It now compares distance from the Moon's centre with one radius. Measured that way, GMAT and the engine agreed to under 10 m with DE421.
- GMAT in SPICE mode: only the first run in a GMAT installation succeeded. GMAT checks planet data a hair before the kernel's coverage start, SPICE logs a harmless SPKINSUFFDATA warning to `OUTPUT_PATH/GMATSpiceKernelError.txt`, and on every later run SPICE could not reopen that file and aborted after the mission had finished. The runner now moves the file into each run's folder, and runs each script in its own process.
- Web lab wording: windows with no published result are described as leads to check, not discoveries.

**Checked during this release**
- Engine positions against CSPICE on the same kernel, 2026 to 2046: identical to under 1 mm (new `tests/test_ephem_spice.py`). The test is sensitive: pointed at DE440 it reports the expected 0.47 km difference for Mars.
- DE442 against DE421, 2026 to 2047: Mars up to 0.97 km, Earth 0.23 km, Moon 9 m. DE442 against DE440: Mars 0.53 km, Earth 20 m, Moon 0.3 m.
- NASA handbook baseline gate: unchanged at the published precision (2035 +0.073, 2037 −0.082 km²/s²); the minimum C3 values move by about 4×10⁻⁸ km²/s².
- 2035 fast survey: unchanged (88 m/s, 20%).
- 2035 full model with DE442: saving 109.1 m/s (published with DE421: 108.3 m/s). The optimiser settles on a neighbouring trajectory: same launch and flyby days, departure burn 3569.8 m/s (published 3570.5), flyby 116 km (published 124 km), Mars arrival 11 January 2036 (published 5 January). The launch-energy reduction stays at 24%. With `SARIN_EPHEMERIS=de421` the engine reproduces the published trajectory exactly.
- GMAT in SPICE mode, all four published trajectories in one container: all pass. Flyby time within 0.003 s; flyby altitude within 70 m (2035 123.62 vs 123.69 km, 2037 189.99 vs 189.98, 2039 142.03 vs 142.07, 2041 135.43 vs 135.49); corrections 1.02 to 3.26 m/s; Mars arrival 298 to 317 km.
- End to end on GitHub's runners with DE442: T1 survey, T2 optimisation (109 m/s, same as locally), then GMAT on that exact trajectory: flyby time within 0.007 s, flyby altitude 115.91 vs 115.96 km, correction 2.75 m/s, Mars arrival 306 km. Trust level T3.
- The browser lab runs on the DE442 kernel under Pyodide and gives the same 2043 result as the installed engine (122 m/s, 31%).

## 0.2.0 (December 2026)

**New**
- `sarin optimize <year>`: full-model optimisation (trust level T2) in one command. Chains the exact steps of the Sarin window paper (patched-conic seed, Nelder-Mead refinement, SLSQP on the flyby, SLSQP on the best direct launch in the same model) and runs seven T2 acceptance checks. Optimiser convergence is judged in a machine-independent way: SLSQP's success flag, or a restart that cannot improve the result by more than 0.1 m/s. Outputs JSON, no pickles.
- `sarin verify --from runs/optimize_<year>.json`: GMAT check of any optimised window, not only the four published ones.
- `sarin card <year>`: plain-language result card. The trust level (T1, T2, T3) is decided from saved files; T3 requires that GMAT checked the exact optimised trajectory.
- `sarin publish-kit <year> --author ...`: write-up, Zenodo metadata, copies of all outputs and SHA-256 checksums, so anyone can publish a result under their own name.
- `sarin windows`: the ten Mars windows the engine knows (2026 to 2046) and which are still open.
- `sarin survey --json`, provenance manifest for every survey and optimisation.
- GitHub Actions `full-pipeline`: baseline, survey, full model and GMAT on GitHub's runners for any window, no install. On pull requests it re-runs 2035 end to end and requires the published 108.3 m/s saving.
- Tests for solutions, trust levels, cards and kits; a slow test that reproduces the published 2035 result.

**Fixed**
- Trust levels now T1/T2/T3 everywhere (the README called the GMAT level T4).
- Citations point to the all-versions DOI of the Sarin window paper (10.5281/zenodo.24658263).
- Survey no longer prints numerical warnings from infeasible geometries; unknown windows give a clear message.

**Checked during this release**
- Survey output for 2035 reproduces the paper's saved survey grid to machine precision.
- Solutions rebuilt from the paper's saved full-model results match the stored GMAT solutions exactly for 2035, 2037, 2039 and 2041.
- Baseline gate: 2035 and 2037 within 0.08 km²/s² of NASA/TM-2010-216764.

## 0.1.0 (November 2026)
First public release: baseline gate, fast survey, GMAT verification of the four Sarin windows, browser lab.
