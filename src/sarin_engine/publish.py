"""Result cards and publish kits.

    sarin card 2043                      # plain-language card from whatever runs exist
    sarin publish-kit 2043 --author "Ada Lovelace" --affiliation "Some High School"

Every number comes from saved run outputs (survey .npz, optimize_<year>.json, GMAT check.json),
never typed by hand. The trust level is decided by which checks have actually passed:
    T1  fast patched-conic survey only (a lead, not a result)
    T2  full-model optimisation with all T2 checks passing
    T3  T2 plus every GMAT gate passing (independently checked)
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import shutil
from pathlib import Path

from . import __version__, ephem

ENGINE_URL = "https://github.com/AstroTaj91/sarin-engine"
SARIN_WINDOW_DOI = "10.5281/zenodo.24658263"
PRIOR_WORK = [
    "Nozomi (Planet-B), ISAS/JAXA, launched 1998: lunar swingbys on the way to Mars.",
    "Oliveira (2017) and Rosa (2020): Earth-Moon-Mars single lunar flyby trajectory studies.",
    f"Sarin, T. (2026). Lunar Gravity Assist Access to High-Energy Mars Launch Opportunities, 2035 to 2041. "
    f"Zenodo. doi:{SARIN_WINDOW_DOI}",
    "Burke, Falck and McGuire (2010), NASA/TM-2010-216764: direct-launch Mars baselines used for the engine's baseline gate.",
    "Lidov and Teslenko (1994, 1995): lunar gravity assists on flights to near-Earth asteroids and comets.",
    "ESA's Juice, 19 to 20 August 2024: the first lunar-Earth gravity assist (Moon, then Earth, on the way to Venus and Jupiter). "
    "Schoenmaekers et al. (2014), IAC-14-C1.9.12; Dietz, Boutonnet and Budnik (2026), Ann. Geophys. 44, 1131, doi:10.5194/angeo-44-1131-2026.",
    "Graham, Englander, Rattenbury and Cater (2020), AAS 20-436: low-thrust escape from lunar gravity assists, then a transfer to Venus.",
]


def _load(path: Path):
    return json.loads(path.read_text()) if path.is_file() else None


def gather(window: str, rundir: str | Path = "runs", gmatdir: str | Path = "gmat_runs") -> dict:
    """Collect every saved output for a window and decide the trust level from them."""
    window = str(window)
    run, gm = Path(rundir), Path(gmatdir)
    out = {"window": window, "files": [], "survey": None, "optimize": None, "gmat": None}
    npz = run / f"w421_{window}.npz"
    if npz.is_file():
        from .report import result
        out["survey"] = result(str(npz), window)
        out["files"].append(npz)
    opt = run / f"optimize_{window}.json"
    if opt.is_file():
        out["optimize"] = _load(opt)
        out["files"].append(opt)
        man = run / f"optimize_{window}.manifest.json"
        if man.is_file():
            out["files"].append(man)
    chk = gm / window / "check.json"
    if chk.is_file():
        out["gmat"] = _load(chk)
        out["files"].append(chk)
        scr = gm / window / f"sarin_{window}.script"
        if scr.is_file():
            out["files"].append(scr)

    t2 = bool(out["optimize"]) and all(out["optimize"]["t2_checks"].values())
    t3 = t2 and bool(out["gmat"]) and bool(out["gmat"].get("passed"))
    if t3:
        # the GMAT check must be of this exact optimised solution
        sol = out["optimize"]["solution_for_gmat"]
        t3 = abs(out["gmat"]["departure_dv_ms_engine"] - sol["departure_dv_kms"] * 1000) < 1e-3
    out["trust_level"] = "T3" if t3 else "T2" if t2 else "T1" if out["survey"] else None
    return out


def card(g: dict) -> str:
    w, lvl = g["window"], g["trust_level"]
    if lvl is None:
        return f"No runs found for window {w}. Start with: sarin survey {w}"
    label = {"T1": "LEAD (T1): fast survey only, not yet a checked result",
             "T2": "FULL MODEL (T2): optimised, not yet independently checked",
             "T3": "INDEPENDENTLY CHECKED (T3): reproduced in NASA's open source GMAT"}[lvl]
    lines = [f"# Mars window {w}: Moon flyby versus direct launch", "", f"**Trust level:** {label}", ""]
    if g["optimize"]:
        o = g["optimize"]
        m, d = o["moon"], o["direct"]
        lines += [
            "| | Direct launch | With a Moon flyby |",
            "|---|---|---|",
            f"| Launch date | {d['launch_date']} | {m['launch_date']} |",
            f"| Lunar flyby | none | {m['flyby_date']}, {m['flyby_altitude_km']:.0f} km above the Moon |",
            f"| Mars arrival | {d['arrival_date']} | {m['arrival_date']} |",
            f"| Burn from 200 km Earth orbit | {d['total_dv_ms']:.0f} m/s | {m['total_dv_ms']:.0f} m/s |",
            f"| Launch energy C3 (km²/s²) | {d['c3']:.2f} | {m['c3_equivalent']:.2f} (equivalent) |",
            f"| Arrival speed at Mars, v∞ | {d['arrival_vinf_kms']:.2f} km/s | {m['arrival_vinf_kms']:.2f} km/s |",
            "",
            f"**Saving from the Moon:** {o['saving_ms']:.0f} m/s ({o['c3_reduction_pct']:.0f}% less launch energy), full model.",
        ]
    elif g["survey"]:
        s = g["survey"]
        lines += [
            f"- Best direct launch: C3 {s['direct']['c3']} km²/s² on {s['direct']['launch_date']} "
            f"(burn {s['direct']['dv_ms']} m/s)",
            f"- Best with a Moon flyby: C3-equivalent {s['moon']['c3_equivalent']} (flyby {s['moon']['flyby_date']}, "
            f"burn {s['moon']['dv_ms']} m/s)",
            f"- Saving (fast survey): {s['saving_ms']} m/s ({s['c3_reduction_pct']}% less launch energy)",
        ]
    if g["gmat"]:
        gt = g["gmat"]["gates"]
        lines += ["", "**GMAT gates:** " + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in gt.items()),
                  f"GMAT correction burn {g['gmat']['correction_ms']} m/s; Mars arrival altitude {g['gmat']['mars_alt_km']} km."]
    nxt = {"T1": f"sarin optimize {w}", "T2": f"sarin verify --from runs/optimize_{w}.json",
           "T3": f"sarin publish-kit {w} --author \"Your Name\""}[lvl]
    lines += ["", f"**Next step:** `{nxt}`"]
    return "\n".join(lines)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kit(window: str, author: str, affiliation: str = "", orcid: str = "", rundir="runs", gmatdir="gmat_runs",
        outdir: str | Path = "publish") -> Path:
    """Write a publish folder: RESULT.md write-up, Zenodo metadata, copies of all outputs, checksums."""
    g = gather(window, rundir, gmatdir)
    if g["trust_level"] is None:
        raise SystemExit(f"No runs found for window {window}. Run `sarin survey {window}` first.")
    w, lvl = g["window"], g["trust_level"]
    dest = Path(outdir) / f"sarin_{w}"
    (dest / "data").mkdir(parents=True, exist_ok=True)
    for f in g["files"]:
        shutil.copy2(f, dest / "data" / Path(f).name)
    sums = {Path(f).name: _sha(Path(f)) for f in g["files"]}
    (dest / "data" / "SHA256SUMS.json").write_text(json.dumps(sums, indent=2))

    kind = {"T1": "lead (fast survey, not independently checked)",
            "T2": "full-model result (not yet independently checked)",
            "T3": "full-model result reproduced in NASA's open source GMAT"}[lvl]
    title = f"Lunar flyby versus direct launch in the {w} Mars window: a Sarin Engine {lvl} {kind.split(' (')[0]}"
    today = _dt.date.today().isoformat()
    body = [
        f"# {title}", "",
        f"**Author:** {author}" + (f", {affiliation}" if affiliation else "") + (f" (ORCID {orcid})" if orcid else ""),
        f"**Date:** {today}  ", f"**Engine:** The Sarin Engine v{__version__} ({ENGINE_URL})", "",
        "## What I asked", "",
        f"Does a single unpowered flyby of the Moon lower the launch energy a spacecraft needs to reach Mars in the {w} "
        "launch window, compared with the best direct launch?", "",
        "## What I found", "", card(g).replace("# Mars window", "### Mars window", 1), "",
        "## How it was computed", "",
        "- Fast survey: patched conics, zero-revolution Lambert transfers (90 to 450 days), lunar flyby at least 100 km, "
        f"Mars arrival v∞ at most 5.65 km/s, {ephem.LABEL} ephemerides.",
        f"- Full model (T2 and above): Sun, Earth, Moon and Mars point masses, {ephem.LABEL}, impulsive burn from a 200 km "
        "circular parking orbit, inclination at least 28.5°, optimised with SLSQP; the direct launch is optimised in the same model.",
        "- Independent check (T3): the trajectory is re-flown in NASA's open source GMAT with fixed pass/fail gates "
        "(departure burn within 1 m/s, flyby time within 1 s, flyby altitude within 1 km, correction under 10 m/s, "
        "Mars arrival altitude 200 to 400 km).",
        "- Before any campaign counts, the engine reproduces NASA's published direct-launch minima "
        "(NASA/TM-2010-216764) within 0.15 km²/s².", "",
        "## Limits", "",
        f"Impulsive burns; point masses only (no Earth oblateness or solar pressure); one local optimum; {ephem.LABEL} ephemerides. "
        + ("This is a fast-survey lead, not a checked result. " if lvl == "T1" else "")
        + ("It has not yet been independently checked in GMAT. " if lvl == "T2" else ""), "",
        "## Prior work", "", *[f"- {p}" for p in PRIOR_WORK], "",
        "## Reproduce", "", "```bash",
        f'pip install "sarin-engine @ git+{ENGINE_URL}"', "sarin baseline", f"sarin survey {w}",
        *( [f"sarin optimize {w}"] if lvl in ("T2", "T3") else [] ),
        *( [f"sarin verify --from runs/optimize_{w}.json"] if lvl == "T3" else [] ),
        "```", "",
        "All numbers above are copied by the engine from the files in `data/` (checksums in `data/SHA256SUMS.json`).", "",
        "## Use of AI", "",
        "The Sarin Engine was written with help from Claude (Anthropic). [Describe here any AI help you used for this "
        "write-up, and confirm you checked it.]", "",
        "## How to cite the engine", "",
        f"Sarin, T. The Sarin Engine (v{__version__}). Tempus Innovation Corp. {ENGINE_URL}",
    ]
    (dest / "RESULT.md").write_text("\n".join(body) + "\n")

    creator = {"name": author}
    if affiliation:
        creator["affiliation"] = affiliation
    if orcid:
        creator["orcid"] = orcid
    meta = {
        "metadata": {
            "title": title,
            "upload_type": "publication",
            "publication_type": "preprint" if lvl != "T1" else "workingpaper",
            "description": f"Sarin Engine {lvl} result for the {w} Mars launch window: {kind}. "
                           "Includes all run outputs, checksums and the commands to reproduce them.",
            "creators": [creator],
            "keywords": ["astrodynamics", "lunar gravity assist", "Mars", "launch window", "Sarin Engine", lvl],
            "license": "cc-by-4.0",
            "related_identifiers": [
                {"identifier": ENGINE_URL, "relation": "isDerivedFrom", "resource_type": "software"},
                {"identifier": SARIN_WINDOW_DOI, "relation": "references", "resource_type": "publication-preprint"},
            ],
            "notes": "Produced with The Sarin Engine. Numbers are copied from saved run outputs.",
        }
    }
    (dest / "zenodo_metadata.json").write_text(json.dumps(meta, indent=2))
    (dest / "HOW_TO_PUBLISH.md").write_text(
        "# How to publish this under your name\n\n"
        "1. Read RESULT.md. Fill in the AI-use paragraph honestly. Add anything you learned.\n"
        "2. Ask a teacher, mentor or the Sarin Engine community to try to break it (open an issue on GitHub).\n"
        "3. Go to https://zenodo.org, sign in, click New upload, and upload RESULT.md (or a PDF of it) and the data/ folder.\n"
        "4. Copy the title, description, keywords and licence from zenodo_metadata.json. Add yourself as creator.\n"
        "5. Publish. You get a permanent DOI. Post the DOI on the Sarin Engine GitHub so it can be listed.\n\n"
        + ("This is a T1 lead. Publish it as a working paper and say clearly it is not yet checked, "
           "or run `sarin optimize` and the GMAT check first.\n" if lvl == "T1" else "")
        + "A result of \"the Moon does not help\" is still a result. Publish it too.\n")
    return dest
