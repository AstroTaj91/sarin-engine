# The Sarin Engine

**Find, verify and report under-studied spacecraft trajectory opportunities.** Open source. Bring your own keys.

The Sarin Engine grew out of the *Sarin window* study (lunar gravity assist access to the 2035 to 2041 Mars launch windows, [doi:10.5281/zenodo.24658263](https://doi.org/10.5281/zenodo.24658263)). It turns that one manual study into a repeatable pipeline. Every candidate trajectory must pass a series of gates before it is reported:

1. Generate candidate ideas (mission, technique, launch window)
2. Novelty check against the literature
3. Fast patched-conic survey
4. Full-model optimization with real ephemerides
5. **Independent verification in NASA GMAT**
6. Red-team agent tries to break the result
7. Human expert review
8. Publish code, data and DOI

> **Status: v0.2.0.** Stages 3 to 5 and 8 run end to end for Earth–Moon–Mars departures in any of ten Mars windows (2026 to 2046): one command each for the survey, the full model and the GMAT check, plus a publish kit. The agent stages (1, 2, 6) are in development. Targets other than Mars (for example near-Earth asteroids) are planned.

## Quick start: from a question to a checked result

```bash
pip install "sarin-engine[gmat] @ git+https://github.com/AstroTaj91/sarin-engine"
sarin baseline                      # 1. prove the engine: must match NASA's handbook (PASS)
sarin windows                       # 2. pick a window; "open" ones have no published Moon-flyby result here
sarin survey 2043                   # 3. fast survey, trust level T1 (about 20 s)
sarin optimize 2043                 # 4. full model, flyby and direct, trust level T2 (tens of minutes)
sarin verify --from runs/optimize_2043.json   # 5. independent check in NASA's open source GMAT, T3
sarin card 2043                     # 6. plain-language result card
sarin publish-kit 2043 --author "Your Name" --affiliation "Your School"   # 7. write-up + Zenodo metadata
```

No install at all? Fork this repository, open **Actions → full-pipeline → Run workflow**, type a window year, and GitHub runs steps 1 to 6 (including GMAT) and gives you the results to download.

## Trust levels

| Level | Means | How you get it |
|---|---|---|
| **T1** | Fast patched-conic survey. A lead, not a result. | `sarin survey` |
| **T2** | Full-model optimisation of both the flyby and the best direct launch, with every T2 check passing (optimum found: SLSQP converged, or a restart cannot improve it by more than 0.1 m/s; 200 km parking orbit, flyby ≥ 100 km, inclination ≥ 28.5°, residual < 1 m/s). | `sarin optimize` |
| **T3** | T2, plus every GMAT gate passing on that exact trajectory. Independently checked. | `sarin verify --from ...` |

The trust level on a result card is decided by the engine from the saved files, never typed by hand.

## Web explorer

`web/explorer` is the Sarin Window Explorer: the animated 2035 trajectory, a "which windows can my rocket reach?" tool, and a stage-by-stage view of the first pipeline run. Build it with `python web/explorer/build.py` and host the resulting `index.html` on any static host (GitHub Pages, Vercel, Netlify). It needs no keys and no server.

## Bring your own keys

**All of the physics runs with no keys at all:** surveys, optimization, baselines and GMAT verification. Keys only switch on the optional AI agent layer, and they are always *yours*.

| Variable | Enables | Get one |
|---|---|---|
| `ANTHROPIC_API_KEY` | Agent layer: idea generation, novelty checks, red team | console.anthropic.com |
| `ADS_DEV_KEY` | NASA ADS literature search | ui.adsabs.harvard.edu → Settings → API Token |
| `GMAT_ROOT` | Local GMAT verification | GMAT R2025a or R2026a install |

Put them in your environment or a local `.env` file (copy `.env.example`). The engine never stores, logs or prints them, and sends them only to the provider they belong to. Set a monthly spend limit in your Anthropic console.

## Three ways to run it

**1. Python package**
```bash
pip install "sarin-engine[gmat] @ git+https://github.com/AstroTaj91/sarin-engine"
sarin doctor          # what is installed and enabled
sarin baseline        # reproduce NASA handbook direct-launch minima (must PASS)
sarin gmat-script 2035
sarin verify 2035     # needs GMAT_ROOT
```

**2. Fork and run on GitHub (no install)**
Fork this repository, open the **Actions** tab, and run **full-pipeline** with a window year: GitHub runs the baseline gate, survey, full model and GMAT check, then uploads the files and a result card. **gmat-verify** re-checks the four published Sarin windows. GitHub's runners run GMAT R2026a in a container. To use the agent layer later, add your own keys under *Settings → Secrets and variables → Actions*.

**3. Docker**
The GMAT workflow uses the community image `ghcr.io/astro-tools/gmat:R2026a` (GMAT preinstalled). A Sarin Engine image is planned.

## Launch period and phasing loops (new, unreleased)

`sarin window-width 2035` turns the fast survey into a **launch period**: the number of days a rocket can launch, for a burn budget set relative to the window's best direct launch (margins 0, 25, 50 and 100 m/s). It compares the best direct launch with the best single lunar flyby (trust level T1).

`sarin loops 2035` adds **phasing loops** in front of a stored lunar-flyby trajectory, in the full Sun-Earth-Moon model (trust level T2). The spacecraft first coasts one to three revolutions of a high Earth orbit, then makes the departure burn at its last perigee. The flyby and the Mars transfer are unchanged, so the launch can move days to weeks earlier, at the cost of the small extra burn reported for each date. STEREO (2006) and TESS (2018) flew this way. BepiColombo's mission analysis published the same idea (Campagnola, Jehn & Corral 2004). The numbers for the 2035 to 2041 Mars windows are a data product, not a discovery: see `docs/protocols/phase1_loops.md` and the prior-art audit beside it.

**Phase 1c (2035).** Phase 1c adds loops in front of five direct departures, 3 to 6 loops on the Moon route, and a tilt-limit sweep. With a rocket sized for the Moon route, only the Moon route with loops flies: 25 unbroken launch days (30 May to 23 June). With 50 m/s to spare over the best direct launch, direct with loops gives 36 unbroken days and either route gives 40. Launches around 31 May to 3 June send the loops close to the Moon, which makes them costly. Many solves there stop at the solver's evaluation limit, so the early edges are lower bounds. See `CHANGELOG.md` and `docs/figures/phase1c_launch_windows_2035.png`.

`sarin loops 2035 --gmat data/loops/loops_2035_cases.json` flies selected loop cases forward in GMAT. Each run checks that the spacecraft reaches the departure perigee on time and at the right radius, then applies every single-flyby gate (T3). The `loops-gmat` GitHub Actions workflow runs this check with no install.

## Earth-orbit plane changes with one lunar flyby (new in 0.4.0)

`sarin plane-change GEO-50` (or `GEO-28.5`, `GEO-51.6`, `GEO-80`, `RGEO-28.5`, `all`) finds the cheapest
two-impulse transfer from an inclined low Earth orbit through one lunar flyby to geostationary or
retrograde geostationary orbit, and compares it with Hohmann and bi-elliptic transfers that change the
plane with burns. `sarin plane-change --gmat` re-flies the saved cases in GMAT; `sarin plane-change --cr3bp`
runs the three-body method check. The question is the one studied by Jah, Potterveld, Rustick & Madler
(1999, AAS 99-107); results, benchmarks and the pre-declared protocol are in `data/earthplane/`.

## Verification gates

A trajectory counts as independently checked (trust level T3) only if GMAT agrees with the engine on all of these:

| Check | Pass if |
|---|---|
| Departure burn | within 1 m/s |
| Lunar flyby time | within 1 s |
| Lunar flyby altitude | within 1 km |
| Correction burn GMAT needs to reach Mars | under 10 m/s |
| Mars arrival altitude after targeting | 200 to 400 km |

Every campaign must also reproduce the NASA handbook's direct-launch minima (NASA/TM-2010-216764) within 0.15 km²/s² before its results count.

## Model and limits

Survey: patched conics, zero-revolution Lambert transfers of 90 to 450 days, lunar flyby at least 100 km, Mars arrival v∞ at most 5.65 km/s. Full model: Sun, Earth, Moon and Mars point masses with JPL DE442 ephemerides; impulsive burn from a 200 km circular parking orbit; inclination at least 28.5°; SLSQP optimisation; cruise beyond 40 days as a two-body arc with the mismatch carried as a correction burn. Not modelled: finite burns, Earth oblateness, solar radiation pressure. Each run finds one local optimum.

**Other planets.** The engine covers Mars only. Whether a lunar flyby helps for Venus or Jupiter has not been tested. ESA's Juice used the Moon and then Earth (a lunar-Earth gravity assist, August 2024) on its way to Jupiter, which is a different problem from the single outbound flyby treated here; see `docs/other_planets.md` for the credit and for what a Venus or Jupiter version would need.

## Planetary ephemeris (SPICE)

Every stage reads planet, Moon and Sun positions from **JPL's DE442 planetary ephemeris as a SPICE SPK kernel**, the format NASA's Navigation and Ancillary Information Facility (NAIF) distributes and mission navigators use. The T3 check runs GMAT in SPICE mode on the same file, so all three trust levels fly through identical planet positions.

- `src/sarin_engine/data/kernels/de442_2025_2051.bsp` is the 2025 to 2051 slice of NAIF's `de442.bsp`. It was cut only after the full file's MD5 matched the value NAIF publishes, and every segment was then read back with NAIF's own CSPICE toolkit and compared with the full file. Hashes and check results are in `de442_provenance.json`; rebuild it yourself with `python tools/make_kernels.py de442.bsp`.
- `planet_centers_2025_2051.bsp` places the centres of Mars and the outer planets at their system barycentres, because DE files contain only the barycentres and GMAT's SPICE mode models planet centres. For Mars the real offset is under 0.3 m.
- `tests/test_ephem_spice.py` checks the engine's positions against CSPICE on every change (agreement to under 1 mm).
- To use another kernel (for example NAIF's full `de442.bsp` beyond 2051): `SARIN_SPK=/path/to/kernel.bsp`.
- To reproduce results published with v0.2.0 and the Sarin window paper exactly: `SARIN_EPHEMERIS=de421`.

Over 2026 to 2047, DE442 and the DE421 used before differ by at most about 1 km for Mars, 0.2 km for Earth and 9 m for the Moon, which is why published results did not move (see CHANGELOG).

## Default models (agent layer)

| Role | Default | Override |
|---|---|---|
| Idea generation | `claude-opus-5-5` | `SARIN_MODEL_IDEAS` |
| Red team | `claude-opus-5-5` | `SARIN_MODEL_RED_TEAM` |
| Novelty decision | `claude-fable-5-2` | `SARIN_MODEL_NOVELTY` |
| Abstract triage | `claude-haiku-5-5` | `SARIN_MODEL_TRIAGE` |
| Result cards | `claude-sonnet-5-5` | `SARIN_MODEL_REPORTS` |

## How this was built

Taj Sarin directs the project; much of the code is written with Claude (Anthropic). Every result is checked against independent software (GMAT) and published baselines, and every claimed finding goes to human expert review. If you find a mistake, please open an issue. That is the point of making it open.

## Citation

See `CITATION.cff`. For the software paper, cite [doi:10.5281/zenodo.24715624](https://doi.org/10.5281/zenodo.24715624). For the Sarin window results, cite [doi:10.5281/zenodo.24658263](https://doi.org/10.5281/zenodo.24658263).

## License

MIT
