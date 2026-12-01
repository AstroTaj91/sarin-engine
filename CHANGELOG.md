# Changelog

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
