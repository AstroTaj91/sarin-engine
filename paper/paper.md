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
date: 1 December 2026
bibliography: paper.bib
---

# Summary

The Sarin Engine is an open-source Python package and set of GitHub workflows that take a spacecraft trajectory question from a first look to an independently checked, citable result. A user asks a narrow question, for example "does one flyby of the Moon lower the launch energy needed to reach Mars in the 2043 window?", and the engine answers it in three stages of increasing trust. **T1** is a fast patched-conic survey (about 20 seconds). **T2** is a full-model optimisation of both the lunar-flyby trajectory and the best direct launch, using Sun, Earth, Moon and Mars point masses and JPL's DE442 planetary ephemeris, an update of DE440 [@park2021], read from a SPICE kernel distributed by NASA's Navigation and Ancillary Information Facility [@acton1996; @acton2018]. **T3** re-flies the exact T2 trajectory in NASA's open source General Mission Analysis Tool, GMAT [@hughes2014], in SPICE mode on the same kernel, and applies fixed pass/fail gates. Before any campaign counts, the engine must reproduce NASA's published direct-launch minima for Mars [@burke2010].

The engine decides the trust level itself, from saved output files, and a `publish-kit` command turns those files into a write-up, Zenodo metadata and checksums, so that a student or independent researcher can publish a result under their own name with every number traceable to code and data. The physics needs no accounts or API keys, and the whole pipeline, including GMAT, can run on GitHub's free runners from a forked repository.

Version 0.3.0 covers Earth–Moon–Mars departures with a single unpowered lunar flyby in ten Mars windows from 2026 to 2046.

# Statement of need

Finding a new trajectory opportunity is within reach of anyone with a laptop. Showing that it is real is not. The tools that can check a trajectory to professional standards, such as GMAT, expect an expert user, and the gap between a promising survey number and a checked result is where most amateur and student work stops. AI coding assistants have made the first part easier still, and the second part more urgent: an expert study found that about a quarter of AI-generated research proposals closely copied existing work without credit, and that automated plagiarism detectors missed them [@gupta2025]. Results produced with AI help need visible, mechanical checks.

The Sarin Engine is built around that problem. It does not claim that its own numbers are right; it makes them pass gates that do not depend on it:

1. a baseline gate against a published NASA handbook (direct-launch C3 within 0.15 km²/s²);
2. seven T2 checks on every optimised trajectory (an optimum is found for both the flyby and the direct case, meaning the optimiser converged or a restart from its solution cannot improve it by more than 0.1 m/s; perigee on the 200 km parking orbit, flyby altitude at least 100 km, inclination at least 28.5°, residual correction under 1 m/s for both the flyby and the direct case);
3. five GMAT gates on the same trajectory (departure burn within 1 m/s, lunar flyby time within 1 s, flyby altitude within 1 km, GMAT correction burn to reach Mars under 10 m/s, Mars arrival altitude 200 to 400 km after B-plane targeting).

The intended users are students, educators and independent researchers who want to ask real questions about launch windows and gravity assists, and professionals who want a quick, reproducible second opinion on a lunar-assist opportunity.

# State of the field

GMAT [@hughes2014] is a high-fidelity, open-source mission design tool and is used here as the independent checker. It is not a search tool, and setting up a targeting problem requires experience. The NASA Ames Trajectory Browser [@foster2012] is a web search engine over precomputed impulsive trajectories to planets and small bodies, including simple gravity assists on outbound legs; it is valuable for exploration and teaching, but it searches precomputed solutions rather than optimising and independently checking a user's own case. pykep [@pykep] is a widely used astrodynamics toolbox (Lambert solvers, propagators, optimisation building blocks) aimed at researchers who assemble their own pipelines. The NASA Mars handbook [@burke2010] provides direct-launch porkchop data for 2026 to 2045 but no lunar-assist options.

Earth–Moon–Mars single-flyby trajectories are not new: they were studied for earlier windows by @oliveira2017 and @rosa2020, and the engine grew out of a study of the 2035 to 2041 windows [@sarin2026]. What the Sarin Engine adds is not the route but the workflow: an end-to-end, open pipeline in which survey, full model, independent check and publication are each a single command, the trust level is computed rather than asserted, and every run carries a provenance record.

# Software design

The package (about 1,600 lines of Python, built on NumPy, SciPy, Astropy and jplephem [@harris2020; @virtanen2020; @astropy2022]) is organised by stage:

- `search421` (T1): a vectorised grid over lunar flyby date, departure C3 and out-of-plane angle; zero-revolution Lambert legs from Earth to Mars; patched-conic lunar flyby with a 100 km altitude floor.
- `fullmodel`, `fb`, `fb_opt`, `fd_opt` and `optimize` (T2): the best survey point seeds a lunar-periapsis state that is integrated backward to perigee and forward to Mars (DOP853, relative tolerance 10⁻¹¹), refined with Nelder–Mead and then optimised with SLSQP [@kraft1988] under the parking-orbit, flyby-altitude and inclination constraints. The best direct launch is optimised in the same model and constraints, so the reported saving compares like with like.
- `gmat` (T3): writes a GMAT script from the post-departure-burn state, propagates through the lunar flyby, targets one correction burn three days later to a Mars B-plane radius for a 300 km periapsis, and parses GMAT's report against the gates.
- `publish` and `provenance`: result cards, publish kits and per-run manifests recording the engine version, git commit, package versions, ephemeris and SHA-256 hashes of every output.

Three design rules run through the code. Numbers in any report are copied from saved outputs, never typed. Outputs are JSON and NumPy files, not pickles, so they can be shared safely. The trust level is a function of the files present: a GMAT pass only upgrades a result to T3 if GMAT checked the exact optimised trajectory.

The same survey also runs in the browser through Pyodide, with no installation. A `full-pipeline` GitHub Actions workflow runs the baseline gate, survey, full model and GMAT check for any window on GitHub's runners, using a community container image with GMAT R2026a. On every pull request that touches the physics, it re-runs the 2035 window end to end and fails unless the published saving is reproduced.

# Research impact statement

The engine reproduces its source study. For the 2035 window, `sarin optimize` recovers the published result [@sarin2026] (lunar-flyby departure burn 3570.5 m/s, best direct launch 3678.8 m/s, saving 108.3 m/s), and its fast survey reproduces the paper's saved survey grid to machine precision. Solutions rebuilt from the paper's saved full-model results match the stored GMAT inputs exactly for all four published windows (2035, 2037, 2039, 2041), whose savings range from 68 to 108 m/s. Re-running the optimisation with current NumPy and SciPy releases moves the optimum by under 1 s in flyby time, 11 m in flyby altitude and 0.002 m/s in departure burn, well inside the GMAT gates. The `full-pipeline` workflow repeats this from scratch on GitHub's runners: it re-optimised the 2035 window (saving 108.3 m/s) and GMAT R2026a then confirmed the freshly optimised trajectory at T3, with the lunar flyby time within 0.002 s, flyby altitude within 0.8 km, a 2.6 m/s correction burn and Mars arrival at 308 km. The baseline gate passes for both handbook windows it checks (differences of +0.073 and −0.082 km²/s²).

Six of the ten windows the engine knows have no published lunar-flyby result from this project. The engine is designed so that each can be taken to a GMAT-checked result, and published, by someone with no prior astrodynamics training. Results produced with the engine will be listed in the repository.

# AI usage disclosure

Much of the code, documentation and this paper's first draft were written by Claude models from Anthropic, including Claude Opus 5.5 (code, simulation and writing) and Claude Fable 5.2 (literature checks and audits), under the author's direction. The author made the core design decisions (the staged trust levels, the choice of GMAT as independent checker, the gate thresholds and the open, bring-your-own-keys model), reviewed and ran the code, and checked the results against GMAT and the published NASA baseline. Every quantitative claim in this paper comes from saved run outputs, continuous-integration logs in the repository, or the cited preprint.

# Acknowledgements

The author thanks the GMAT development team at NASA Goddard Space Flight Center for making GMAT open source, the maintainers of the community GMAT container image, JPL for the DE442 ephemerides, and NASA's Navigation and Ancillary Information Facility for SPICE.

# References
