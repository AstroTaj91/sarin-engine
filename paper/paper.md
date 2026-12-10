---
title: 'The Sarin Engine: an open, verification-gated pipeline for finding and independently checking spacecraft trajectory opportunities'
tags:
  - Python
  - astrodynamics
  - trajectory design
  - lunar gravity assist
  - reproducibility
  - citizen science
authors:
  - name: Taj Sarin
    affiliation: 1
affiliations:
  - name: Tempus Innovation Corp., Canada
    index: 1
date: 10 December 2026
bibliography: paper.bib
---

# Summary

The Sarin Engine is an open-source Python package and set of GitHub workflows that take a spacecraft trajectory question from a first look to an independently checked, citable result. A user asks a narrow question, for example "does one flyby of the Moon lower the launch energy needed to reach Mars in the 2043 window?", and the engine answers it in three stages of increasing trust. **T1** is a fast patched-conic survey (about 20 seconds). **T2** is a full-model optimisation of both the lunar-flyby trajectory and the best direct launch, using Sun, Earth, Moon and Mars point masses and JPL's DE442 planetary ephemeris, an update of DE440 [@park2021], read from a SPICE kernel distributed by NASA's Navigation and Ancillary Information Facility [@acton1996; @acton2018]. **T3** re-flies the exact T2 trajectory in NASA's open source General Mission Analysis Tool, GMAT [@hughes2014], in SPICE mode on the same kernel, and applies fixed pass/fail gates. Before any campaign counts, the engine must reproduce NASA's published direct-launch minima for Mars [@burke2010].

The engine decides the trust level itself, from saved output files, and a `publish-kit` command turns those files into a write-up, Zenodo metadata and checksums, so that a student or independent researcher can publish a result under their own name with every number traceable to code and data. The physics needs no accounts or API keys, and the whole pipeline, including GMAT, can run on GitHub's free runners from a forked repository.

Version 0.4.0 covers Earth–Moon–Mars departures with a single unpowered lunar flyby in ten Mars windows from 2026 to 2046, and adds a second problem: using one lunar flyby to change the plane of an Earth orbit, from an inclined low Earth orbit to geostationary or retrograde geostationary orbit, compared with Hohmann and bi-elliptic transfers that change the plane with burns [@jah1999]. This is version 5 of this paper; it describes software release 0.4.0. Version 5 credits earlier lunar-assist work toward other planets, and states plainly that the engine covers Mars only (see Scope and limits). The changes since earlier versions are listed at the end.

# Statement of need

Finding a new trajectory opportunity is within reach of anyone with a laptop. Showing that it is real is not. The tools that can check a trajectory to professional standards, such as GMAT, expect an expert user, and the gap between a promising survey number and a checked result is where most amateur and student work stops. AI coding assistants have made the first part easier still, and the second part more urgent: an expert study found that about a quarter of AI-generated research proposals closely copied existing work without credit, and that automated plagiarism detectors missed them [@gupta2025]. Results produced with AI help need visible, mechanical checks.

The Sarin Engine is built around that problem. It does not claim that its own numbers are right; it makes them pass gates that do not depend on it:

1. a baseline gate against a published NASA handbook (direct-launch C3 within 0.15 km²/s²);
2. seven T2 checks on every optimised trajectory (an optimum is found for both the flyby and the direct case, meaning the optimiser converged or a restart from its solution cannot improve it by more than 0.1 m/s; perigee on the 200 km parking orbit, flyby altitude at least 100 km, inclination at least 28.5°, residual correction under 1 m/s for both the flyby and the direct case);
3. five GMAT gates on the same trajectory (departure burn within 1 m/s, lunar flyby time within 1 s, flyby altitude within 1 km, GMAT correction burn to reach Mars under 10 m/s, Mars arrival altitude 200 to 400 km after B-plane targeting).

The intended users are students, educators and independent researchers who want to ask real questions about launch windows and gravity assists, and professionals who want a quick, reproducible second opinion on a lunar-assist opportunity.

# State of the field

GMAT [@hughes2014] is a high-fidelity, open-source mission design tool and is used here as the independent checker. It is not a search tool, and setting up a targeting problem requires experience. The NASA Ames Trajectory Browser [@foster2012] is a web search engine over precomputed impulsive trajectories to planets and small bodies, including simple gravity assists on outbound legs; it is valuable for exploration and teaching, but it searches precomputed solutions rather than optimising and independently checking a user's own case. pykep [@pykep] is a widely used astrodynamics toolbox (Lambert solvers, propagators, optimisation building blocks) aimed at researchers who assemble their own pipelines. The NASA Mars handbook [@burke2010] provides direct-launch porkchop data for 2026 to 2045 but no lunar-assist options. NASA's SPICE toolkit [@acton1996; @acton2018] is the standard way to read planetary ephemerides and mission geometry; by design it does not design or optimise trajectories, and the engine uses it as its data layer rather than as a competitor.

Using the Moon's gravity to reshape a spacecraft's path is older than interplanetary gravity assists. In 1959, Luna 3 flew past the Moon to photograph its far side, and the encounter was designed to swing its orbit around so that the images could be sent back with good ground-station coverage [@williams2024]. Lidov and Teslenko later showed that passing close to the Moon on the way out can save roughly 150 m/s of characteristic velocity on flights to asteroids and comets that approach Earth's orbit, and described a method for constructing such trajectories [@lidov1994; @lidov1995]. The Moon can also change the plane of an Earth orbit. Jah, Potterveld, Rustick and Madler examined lunar gravity assists for large plane changes to geostationary and retrograde final orbits and compared them with Hohmann transfers that combine the plane change with their burns [@jah1999]; the technique rescued the AsiaSat-3 satellite as HGS-1 in 1998 [@choi2021], and recent studies give detailed numbers for geostationary transfers from high-latitude launch sites [@choi2021] and for transfers to retrograde geostationary orbit [@he2021]. Earth–Moon–Mars single-flyby trajectories have also been studied for earlier Mars windows [@oliveira2017; @rosa2020], and the engine grew out of a study of the 2035 to 2041 windows [@sarin2026]. The Moon has also been used for gravity assists toward other planets. ESA's Juice, launched in April 2023 on its way to Jupiter, flew past the Moon on 19 August 2024 and past Earth about a day later, the first combined lunar-Earth gravity assist (LEGA) flown by any spacecraft; the Moon raised the speed with which Juice met Earth, and Earth then redirected it toward Venus [@dietz2026; @esa2024]. The concept is credited to Schoenmaekers, Langevin, Boutonnet and Martens [@schoenmaekers2014] and is described as part of the Juice trajectory design by Boutonnet, Langevin and Erd [@boutonnet2024]. That is a different problem from the one this engine solves: the Moon assist there shapes an Earth return long after launch, while the engine treats a single lunar flyby shortly after leaving Earth orbit, on the way out. Graham, Englander, Rattenbury and Cater studied low-thrust escape from lunar gravity assists, started from small-satellite rideshare launches, followed by a low-thrust transfer to Venus [@graham2020]; they do not compare launch energy with a direct launch. Lunar-flyby studies of launch windows are also routine work at space agencies, much of it unpublished. What the Sarin Engine adds is not the route but the workflow: an end-to-end, open pipeline in which survey, full model, independent check and publication are each a single command, the trust level is computed rather than asserted, and every run carries a provenance record.

# Software design

The package (about 3,000 non-blank lines of Python, built on NumPy, SciPy, Astropy, jplephem and spiceypy [@harris2020; @virtanen2020; @astropy2022]) is organised by stage:

- `ephem`: every stage reads planetary positions from one file, a 2.9 MB slice of DE442 covering 2025 to 2051 that ships with the package as a SPICE SPK kernel. The slice is cut from the full kernel after checking it against the checksum NAIF publishes, and a test confirms that the engine's positions agree with NASA's CSPICE library on the same file to under 1 mm. GMAT models planet centres, while the DE files carry the Mars and outer-planet system barycentres, so a second small kernel sets each of those centres equal to its barycentre (for Mars an approximation well under a metre). Setting `SARIN_EPHEMERIS=de421` restores the DE421 ephemeris [@folkner2009] used by version 0.2.0 and the source study.
- `search421` (T1): a vectorised grid over lunar flyby date, departure C3 and out-of-plane angle; zero-revolution Lambert legs from Earth to Mars; patched-conic lunar flyby with a 100 km altitude floor.
- `fullmodel`, `fb`, `fb_opt`, `fd_opt` and `optimize` (T2): the best survey point seeds a lunar-periapsis state that is integrated backward to perigee and forward to Mars (DOP853, relative tolerance 10⁻¹¹), refined with Nelder–Mead and then optimised with SLSQP [@kraft1988] under the parking-orbit, flyby-altitude and inclination constraints. The best direct launch is optimised in the same model and constraints, so the reported saving compares like with like. These are local optimisers: the T2 stationarity check shows that a solution cannot be improved nearby, not that it is the best possible.
- `gmat` (T3): writes a GMAT script that runs in SPICE mode on the same kernel, starts from the post-departure-burn state, propagates through the lunar flyby, targets one correction burn three days later to a Mars B-plane radius for a 300 km periapsis, and parses GMAT's report against the gates. Flyby altitude is compared as distance from the Moon's centre minus one lunar radius (1737.4 km) on both sides.
- `earthplane`, `cr3bp` and `earthplane_gmat` (new in 0.4.0): two-impulse transfers from a circular low Earth orbit through one lunar flyby to a circular geostationary or retrograde geostationary orbit, optimised with SLSQP over departure epoch, orbit node, burn point and burn size in the same DE442 point-mass model; analytic Hohmann and bi-elliptic baselines with the plane change split optimally between burns; a planar circular restricted three-body solver used only as a method check; and a GMAT script that re-flies each transfer from the post-burn state with no correction burn.
- `publish` and `provenance`: result cards, publish kits and per-run manifests recording the engine version, git commit, package versions, ephemeris file and its hash, and SHA-256 hashes of every output.

Three design rules run through the code. Numbers in any report are copied from saved outputs, never typed. Outputs are JSON and NumPy files, not pickles, so they can be shared safely. The trust level is a function of the files present: a GMAT pass only upgrades a result to T3 if GMAT checked the exact optimised trajectory.

The same survey also runs in the browser through Pyodide, with no installation. A `full-pipeline` GitHub Actions workflow runs the baseline gate, survey, full model and GMAT check for any window on GitHub's runners, using a community container image with GMAT R2026a. On every pull request that touches the physics, it re-runs the 2035 window end to end and fails unless the published saving is reproduced.

# Research impact statement

**The engine reproduces its source study.** With the DE421 ephemeris of the source study (`SARIN_EPHEMERIS=de421`), `sarin optimize` recovers the published 2035 result [@sarin2026] exactly: lunar-flyby departure burn 3570.5 m/s, best direct launch 3678.8 m/s, saving 108.3 m/s, flyby 124 km. Its fast survey reproduces the paper's saved survey grid to machine precision, and solutions rebuilt from the paper's saved full-model results match the stored GMAT inputs exactly for all four published windows (2035, 2037, 2039, 2041), whose savings range from 68 to 108 m/s. With DE421, re-running the optimisation with current NumPy and SciPy releases moves the optimum by under 1 s in flyby time, 11 m in flyby altitude and 0.002 m/s in departure burn.

**Moving to DE442 changes positions by about a kilometre at most.** Between 2026 and 2047, DE442 and DE421 differ by up to 0.97 km for Mars, 0.23 km for Earth and 9 m for the Moon. The baseline gate is unchanged at the published precision for both handbook windows it checks (differences of +0.073 and −0.082 km²/s²), and the 2035 fast survey is unchanged (88 m/s, 20% less launch energy).

**On DE442 the 2035 full model has two neighbouring optima.** One is the published trajectory (saving 108.3 m/s, flyby 124 km, Mars arrival 5 January 2036); the other saves 109.1 m/s (departure burn 3569.8 m/s, flyby 116 km, arrival 11 January 2036). Both pass every T2 check, and both give 24% less launch energy than the best direct launch. Which one the optimiser reaches depends on the machine: on GitHub's runners, identical code and inputs reached the 108.3 m/s solution in seven of nine runs on 1 December 2026 and the 109.1 m/s solution in two, and a separate cloud machine reached the 109.1 m/s solution again on 2 December. We report the saving for this window as 108 to 109 m/s and treat the run-to-run difference as a known limitation of local optimisation, not as noise to average away.

**GMAT, in SPICE mode on the same kernel, confirms both.** Re-flying the four published trajectories in GMAT R2026a, all five gates pass for every window: lunar flyby time within 0.003 s, flyby altitude within 70 m (2035: 123.62 vs 123.69 km; 2037: 189.99 vs 189.98; 2039: 142.03 vs 142.07; 2041: 135.43 vs 135.49), correction burns of 1.02 to 3.26 m/s and Mars arrival altitudes of 298 to 317 km. The `full-pipeline` workflow, which re-optimises the 2035 window from scratch on GitHub's runners and then checks the exact result in GMAT, reached T3 for both optima: flyby time within 0.002 s, altitude 123.68 vs 123.75 km, correction 2.62 m/s and arrival at 308 km for the 108.3 m/s solution; flyby time within 0.007 s, altitude 115.91 vs 115.96 km, correction 2.75 m/s and arrival at 306 km for the 109.1 m/s solution. The browser version, running the same kernel under Pyodide, gives the same 2043 survey result as the installed engine (122 m/s, 31% less launch energy).

**Known problems in the underlying tools.** Two problems in widely used tools surfaced during the move to SPICE; both were already known to their maintainers, and the engine works around them. Excerpts written by jplephem 2.24 end part-way through their last 1024-byte record, which CSPICE rejects (SPICE(DAFBEGGTEND)); a fix is proposed in jplephem pull request 69 (<https://github.com/brandon-rhodes/python-jplephem/pull/69>), and the engine's build script pads the file. In SPICE mode, GMAT writes SPICE messages to `GMATSpiceKernelError.txt` and cannot reopen that file on a later run (GMAT ticket GMT-8345, <https://gmat.atlassian.net/browse/GMT-8345>); because GMAT also requests planet states about 1 ms before the kernel's coverage start, every run writes the file, so every second run in an installation fails after the mission completes. The engine moves the file into each run's folder.

**Lunar gravity assists for Earth-orbit plane changes (new in 0.4.0).** Prompted by Moriba Jah, we tested the conclusion of @jah1999, that a lunar gravity assist can be cheaper than a Hohmann transfer with a combined plane change for geostationary and retrograde final orbits. We could not read that paper's tables (it is in paid proceedings), so we compared against open papers that print numbers, under a protocol committed to the repository before the real-ephemeris runs (`data/earthplane/PROTOCOL.md`). This is a reproduction of known results, not a new one. As a method check, a planar three-body solver reproduces the optimum of @he2021 for a transfer from a 167 km equatorial orbit to retrograde geostationary orbit to within 14.8 m/s (4.2657 against 4.2509 km/s at their transfer time of 1.76 time units), with the perilune altitude (590.7 km) inside their published range; the residual is unexplained, because their table of constants could not be read. In the DE442 model, with departures on 11 to 14 January 2028:

| Start orbit | Target | Lunar flyby (m/s) | Best direct (m/s) | Saving (m/s) |
|---|---|---|---|---|
| 185 km, 28.5° | GEO | 4219.3 | 4272.4 | 53.1 |
| 250 km, 50.0° | GEO | 4205.5 | 4530.3 | 324.8 |
| 200 km, 51.6° | GEO | 4218.6 | 4547.8 | 329.2 |
| 300 km, 80.0° | GEO | 4206.3 | 4611.2 | 405.0 |
| 167 km, 28.5° | retrograde GEO | 4256.2 | 4803.6 | 547.4 |

"Best direct" is the cheaper of a Hohmann transfer with the plane change split optimally between its two burns and a bi-elliptic transfer with apogee up to 400,000 km. The conclusion of @jah1999 holds in every case, and the flyby also beats the theoretical bi-parabolic limit by 250 to 282 m/s. The 28.5° case is marginal, as expected from earlier work by Graziani and colleagues, summarised by @choi2021, showing that the lunar route pays off only for launch latitudes above about 26°. Against published values tabulated by @choi2021, the 50° case is within 10 m/s on the translunar burn and 36 m/s on the insertion burn, and the 80° case falls inside their range on both; the 51.6° case misses our pre-declared 50 m/s tolerance on the insertion burn by 2 m/s (1087.8 against 1140 m/s). The retrograde case costs only 5.3 m/s more than the planar optimum of @he2021, although it starts from a 28.5° orbit. GMAT, re-flying each transfer with no correction burn, passes every gate for all five: perilune time within 0.05 s, perilune altitude within 36 m, perigee radius within 1.6 km, final inclination within 0.003° and insertion burn within 0.03 m/s. The model has point-mass gravity, targets the J2000 equator rather than the equator of date, and uses one epoch per case; the full results are in `data/earthplane/RESULTS.md`.

Six of the ten windows the engine knows have no published lunar-flyby result from this project. The engine is designed so that each can be taken to a GMAT-checked result, and published, by someone with no prior astrodynamics training. Results produced with the engine will be listed in the repository.

# Scope and limits

Version 0.4.0 is a Mars tool. Whether one lunar flyby lowers the launch energy needed to reach Venus or Jupiter has not been tested here, and nothing in this paper should be read as a result for any planet other than Mars. A reader of the project's LinkedIn announcement asked about Venus and Jupiter and pointed to Juice; it is a fair question, and this section answers what can be said now.

The physics the engine uses is not specific to Mars, but its code and checks are. The target planet is fixed in the survey, the full model, the baseline gate and the GMAT script; the transfer-time range (90 to 450 days), the launch-energy grid and the arrival-speed limit (5.65 km/s) were chosen for Mars; and the GMAT checks end in a Mars B-plane target. The engine's rule is that no campaign counts until it reproduces a published direct-launch baseline, which for Mars is the NASA Mars handbook [@burke2010]. The author has not found an equivalent published table inside the engine's ephemeris range for other planets: JPL's handbook for Jupiter covers launches from 1985 to 2005 [@sergeyevsky1982], and its Venus volume covers 1991 to 2005, while the bundled DE442 slice covers 2025 to 2051. A Venus or Jupiter version would therefore need a baseline from earlier windows, with a wider ephemeris slice, before it could pass the engine's first gate. The list of changes, in the order they would be made, is in `docs/other_planets.md` in the repository.

# Changes since earlier versions of this paper

Version 5:

- Related work: credits the Juice lunar-Earth gravity assist [@dietz2026; @schoenmaekers2014; @boutonnet2024; @esa2024], and the study of low-thrust transfers to Venus from lunar-flyby rideshare trajectories [@graham2020], and states how each differs from the single outbound lunar flyby treated here.
- New section, Scope and limits: the engine covers Mars only; Venus and Jupiter are untested, and what a new target would need is listed in `docs/other_planets.md`. No software, results or numbers changed.

Version 4:

- New capability (software 0.4.0): Earth-orbit plane changes with one lunar flyby, to geostationary and retrograde geostationary orbit, with a three-body method check, analytic baselines and GMAT checks. Related work now credits @jah1999, @choi2021 and @he2021.

Version 3:

- Related work: credits Luna 3 (1959) and the work of Lidov and Teslenko on lunar gravity assists for flights to near-Earth asteroids and comets [@lidov1994; @lidov1995], and notes that lunar-flyby window studies are routine agency work. No software, results or numbers changed.

Version 2:

- Ephemeris: DE442 read through SPICE in every stage, including GMAT, replacing DE421 (version 1 described software release 0.2.0).
- Correction: version 1 reported GMAT flyby altitudes "within 0.8 km" of the engine. About 0.80 km of that difference came from comparing altitudes computed with two different lunar radii (GMAT 1738.2 km, engine 1737.4 km), not from the trajectories. Compared consistently, the agreement is under 0.1 km, as reported above.
- New: the two DE442 optima for 2035 and their machine dependence; the agreement test against CSPICE; the known problems in jplephem and GMAT.

# AI usage disclosure

Much of the code, documentation and this paper's first draft were written by Claude models from Anthropic, including Claude Opus 5.5 (code, simulation and writing) and Claude Fable 5.2 (literature checks and audits), under the author's direction. The author made the core design decisions (the staged trust levels, the choice of GMAT as independent checker, the gate thresholds and the open, bring-your-own-keys model), reviewed and ran the code, and checked the results against GMAT and the published NASA baseline. Every quantitative claim in this paper comes from saved run outputs, continuous-integration logs in the repository, or the cited preprint.

# Acknowledgements

The author thanks the GMAT development team at NASA Goddard Space Flight Center for making GMAT open source, the maintainers of the community GMAT container image, JPL for the DE442 ephemerides, NASA's Navigation and Ancillary Information Facility for SPICE, Brandon Rhodes and contributors for jplephem, Rob See, whose public comment prompted the move to SPICE, and Moriba Jah and Aaron Rosengren, whose public comments pointed to the routine agency practice and the Soviet work on lunar gravity assists credited above. Moriba Jah also pointed us to his 1999 study of lunar gravity assists for Earth orbit plane changes, which prompted the new plane-change cases. Robert Barthell Garay, whose public comment asked about Venus and Jupiter and pointed to Juice's use of the Moon, prompted the scope section and the credit to lunar-Earth gravity assists.

# References
