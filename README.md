# The Sarin Engine

**Find, verify and report under-studied spacecraft trajectory opportunities.** Open source. Bring your own keys.

The Sarin Engine grew out of the *Sarin window* study (lunar gravity assist access to the 2035 to 2041 Mars launch windows, [doi:10.5281/zenodo.24658264](https://doi.org/10.5281/zenodo.24658264)). It turns that one manual study into a repeatable pipeline. Every candidate trajectory must pass a series of gates before it is reported:

1. Generate candidate ideas (mission, technique, launch window)
2. Novelty check against the literature
3. Fast patched-conic survey
4. Full-model optimization with real ephemerides
5. **Independent verification in NASA GMAT**
6. Red-team agent tries to break the result
7. Human expert review
8. Publish code, data and DOI

> **Status: Phase 0 (foundations).** Stages 3 to 5 exist for Earth–Moon–Mars departures and are tested. The agent stages (1, 2, 6) are in development. See the [design and publication plan](https://claude.ai/artifact/BuiSbTVatm2EUXy2Jga8Ce).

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
Fork this repository, open the **Actions** tab, and run **gmat-verify**. GitHub's runners run GMAT R2026a in a container and upload the results. To use the agent layer later, add your own keys under *Settings → Secrets and variables → Actions*.

**3. Docker**
The GMAT workflow uses the community image `ghcr.io/astro-tools/gmat:R2026a` (GMAT preinstalled). A Sarin Engine image is planned.

## Verification gates

A trajectory counts as independently verified (trust level T4) only if GMAT agrees with the engine on all of these:

| Check | Pass if |
|---|---|
| Departure burn | within 1 m/s |
| Lunar flyby time | within 1 s |
| Lunar flyby altitude | within 1 km |
| Correction burn GMAT needs to reach Mars | under 10 m/s |
| Mars arrival altitude after targeting | 200 to 400 km |

Every campaign must also reproduce the NASA handbook's direct-launch minima (NASA/TM-2010-216764) within 0.15 km²/s² before its results count.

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

See `CITATION.cff`. For the Sarin window results, cite [doi:10.5281/zenodo.24658264](https://doi.org/10.5281/zenodo.24658264).

## License

MIT
