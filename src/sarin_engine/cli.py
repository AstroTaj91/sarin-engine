"""Command line: `sarin <command>`.

    sarin doctor                 check install, optional GMAT, optional keys (never prints key values)
    sarin baseline               reproduce NASA handbook direct-launch minima (gate for every campaign)
    sarin gmat-script 2035       write the GMAT verification script for a Sarin window
    sarin verify 2035 [--all]    run the GMAT check headless (needs GMAT_ROOT + gmat-run)
    sarin survey 2035            patched-conic lunar-assist survey for one window (T1)
    sarin optimize 2043          full-model optimisation, flyby and direct, with T2 checks
    sarin verify --from runs/optimize_2043.json   GMAT check of any optimised window (T3)
    sarin card 2043              plain-language result card from saved outputs
    sarin publish-kit 2043 --author "Your Name"   write-up + Zenodo metadata for your result
    sarin windows                list the Mars windows the engine knows
    sarin plane-change GEO-50    LEO to GEO (or retrograde GEO) with one lunar flyby vs Hohmann/bi-elliptic (T2)
    sarin plane-change --gmat    GMAT check of every saved plane-change case (T3)
    sarin window-width 2035      launch period in days for a rocket budget, direct vs Moon flyby (T1)
    sarin loops 2035             phasing loops before the lunar flyby, launch dates vs extra burn (T2)
    sarin loops 2035 --gmat data/loops/loops_2035_cases.json   GMAT check of loop cases (T3)
    sarin plane-change --cr3bp   method check: reproduce He, Ma & Li (2021) in the planar three-body problem
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .config import settings


def _doctor(_a) -> int:
    s = settings()
    print(f"sarin-engine {__version__}")
    print("Physics layer: ready (no keys needed)")
    try:
        import gmat_run  # noqa: F401
        gr = "installed"
    except ImportError:
        gr = "not installed (pip install 'sarin-engine[gmat]')"
    print(f"GMAT verification: GMAT_ROOT={'set' if s.gmat_root else 'not set'}, gmat-run {gr}")
    print(f"Agent layer: {'enabled' if s.agents_enabled else 'off (set ANTHROPIC_API_KEY to enable)'}")
    print(f"Literature search: {'enabled' if s.literature_enabled else 'off (set ADS_DEV_KEY to enable)'}")
    print("Models: " + ", ".join(f"{k}={v}" for k, v in s.models.items()))
    return 0


def _baseline(a) -> int:
    from .baseline import check_against_handbook
    rows = check_against_handbook(a.tol)
    for r in rows:
        print(f"{r['window']}: engine {r['engine_c3']:.3f}  handbook {r['handbook_c3']:.2f}  diff {r['diff']:+.3f}  "
              f"{'PASS' if r['pass'] else 'FAIL'}")
    return 0 if all(r["pass"] for r in rows) else 1


def _gmat_script(a) -> int:
    from .gmat import solutions, write_script
    p = write_script(solutions()[a.window], a.out or f"sarin_{a.window}.script")
    print(p)
    return 0


def _verify(a) -> int:
    from .gmat import load_solution, solutions, verify_solution
    from .provenance import write_manifest
    if a.from_file:
        sols = [load_solution(a.from_file)]
    else:
        known = solutions()
        wins = list(known) if a.all else [a.window or "2035"]
        for w in wins:
            if w not in known:
                print(f"No stored solution for {w}. Run `sarin optimize {w}`, then `sarin verify --from runs/optimize_{w}.json`.")
                return 2
        sols = [known[w] for w in wins]
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    results, ok = {}, True
    for sol in sols:
        w = str(sol["window"])
        try:
            c = verify_solution(sol, out)
            results[w] = {**asdict(c), "passed": c.passed}
            print(f"{w}: {'PASS' if c.passed else 'FAIL'}  flyby dt {c.flyby_time_diff_s:+.3f}s  "
                  f"flyby alt {c.flyby_alt_gmat_km:.2f} vs {c.flyby_alt_engine_km:.2f} km  "
                  f"correction {c.correction_ms:.2f} m/s  Mars alt {c.mars_alt_km:.0f} km")
            ok &= c.passed
        except Exception as e:  # report, keep going for the other windows
            results[w] = {"error": f"{type(e).__name__}: {e}"}
            print(f"{w}: ERROR {e}")
            ok = False
    (out / "summary.json").write_text(json.dumps(results, indent=2))
    write_manifest(out / "manifest.json", command="verify", args={k: v for k, v in vars(a).items() if k != "f"}, outputs=[out / "summary.json"])
    return 0 if ok else 1


def _survey(a) -> int:
    import warnings
    import numpy as np
    from . import search421
    from .provenance import write_manifest
    from .report import result
    if a.window not in search421.OPT:
        print(f"Unknown window {a.window}. Known: {', '.join(sorted(search421.OPT))}")
        return 2
    os.makedirs(a.outdir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(a.outdir)
    try:
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            search421.run(a.window)
    finally:
        os.chdir(cwd)
    npz = Path(a.outdir) / f"w421_{a.window}.npz"
    write_manifest(Path(a.outdir) / f"w421_{a.window}.manifest.json", command="survey",
                   args={"window": a.window}, outputs=[npz])
    if a.json:
        print(json.dumps(result(str(npz), a.window), indent=2))
    else:
        print(f"wrote {npz}")
        print(summarise(str(npz), a.window))
    return 0


def _optimize(a) -> int:
    from .optimize import optimize, summarise as opt_summary
    from .search421 import OPT
    if a.window not in OPT:
        print(f"Unknown window {a.window}. Known: {', '.join(sorted(OPT))}")
        return 2
    print(f"Full-model optimisation for {a.window}. This takes several minutes per window.")
    r = optimize(a.window, a.outdir, imin=a.imin, progress=print)
    print(json.dumps(r, indent=2, default=str) if a.json else opt_summary(r))
    print(f"wrote {a.outdir}/optimize_{a.window}.json")
    return 0 if r["trust_level"] == "T2" else 1


def _card(a) -> int:
    from .publish import card, gather
    print(card(gather(a.window, a.rundir, a.gmatdir)))
    return 0


def _kit(a) -> int:
    from .publish import kit
    d = kit(a.window, a.author, a.affiliation, a.orcid, a.rundir, a.gmatdir, a.outdir)
    print(f"Publish kit written to {d}. Open HOW_TO_PUBLISH.md next.")
    return 0


def _windows(_a) -> int:
    from .gmat import solutions
    from .search421 import OPT
    stored = solutions()
    print("Mars windows the engine knows (centre date of the search):")
    for w in sorted(OPT):
        import datetime as _d
        if w in stored:
            tag = "published in the Sarin window paper; GMAT solution stored"
        elif OPT[w] < _d.date.today().isoformat():
            tag = "window already passed (useful for practice)"
        else:
            tag = "open: no Moon-flyby result published by this project"
        print(f"  {w}  {OPT[w]}  {tag}")
    return 0


from .report import summarise  # noqa: E402,F401


def _window_width(a) -> int:
    from .search421 import OPT
    from .window_width import run, summarise as ww_summary
    if a.window not in OPT:
        print(f"Unknown window {a.window}. Known: {', '.join(sorted(OPT))}")
        return 2
    margins = tuple(float(x) for x in a.margins.split(","))
    r = run(a.window, a.outdir, margins)
    print(json.dumps(r, indent=2) if a.json else ww_summary(r))
    print(f"wrote {a.outdir}/launch_period_{a.window}.json")
    return 0


def _loops(a) -> int:
    if a.gmat:
        from .gmat import verify_loops
        res = verify_loops(a.gmat, a.gmat_outdir, a.window)
        return 0 if res and all(r.get("passed") for r in res.values()) else 1
    from .loops import run, summarise as lp_summary
    counts = tuple(int(x) for x in a.loops.split(","))
    r = run(a.window, a.outdir, counts=counts, step_days=a.step, from_file=a.from_file, progress=print)
    print(json.dumps(r, indent=2, default=str) if a.json else lp_summary(r))
    print(f"wrote {a.outdir}/loops_{a.window}.json")
    return 0


def _plane_change(a) -> int:
    if a.cr3bp:
        from .cr3bp import reproduce
        out = reproduce()
        d = Path(a.outdir, "method_check")
        d.mkdir(parents=True, exist_ok=True)
        Path(d, "cr3bp_he_ma_li_2021.json").write_text(json.dumps(out, indent=2, default=float))
        return 0
    if a.gmat:
        from .earthplane_gmat import verify_all
        res = verify_all(a.outdir, a.gmat_outdir)
        return 0 if res and all(r.get("passed") for r in res.values()) else 1
    from .earthplane import CASES, run_case
    cases = list(CASES) if a.case in (None, "all") else [a.case]
    for c in cases:
        run_case(c, outdir=a.outdir)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="sarin", description="The Sarin Engine")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(f=_doctor)
    b = sub.add_parser("baseline"); b.add_argument("--tol", type=float, default=0.15); b.set_defaults(f=_baseline)
    g = sub.add_parser("gmat-script"); g.add_argument("window"); g.add_argument("--out"); g.set_defaults(f=_gmat_script)
    v = sub.add_parser("verify"); v.add_argument("window", nargs="?")
    v.add_argument("--all", action="store_true"); v.add_argument("--outdir", default="gmat_runs")
    v.add_argument("--from", dest="from_file", help="optimize_<year>.json or a solution JSON"); v.set_defaults(f=_verify)
    s = sub.add_parser("survey"); s.add_argument("window"); s.add_argument("--outdir", default="runs")
    s.add_argument("--json", action="store_true"); s.set_defaults(f=_survey)
    o = sub.add_parser("optimize"); o.add_argument("window"); o.add_argument("--outdir", default="runs")
    o.add_argument("--imin", type=float, default=28.5, help="minimum parking-orbit inclination, deg")
    o.add_argument("--json", action="store_true"); o.set_defaults(f=_optimize)
    c = sub.add_parser("card"); c.add_argument("window"); c.add_argument("--rundir", default="runs")
    c.add_argument("--gmatdir", default="gmat_runs"); c.set_defaults(f=_card)
    k = sub.add_parser("publish-kit"); k.add_argument("window"); k.add_argument("--author", required=True)
    k.add_argument("--affiliation", default=""); k.add_argument("--orcid", default="")
    k.add_argument("--rundir", default="runs"); k.add_argument("--gmatdir", default="gmat_runs")
    k.add_argument("--outdir", default="publish"); k.set_defaults(f=_kit)
    sub.add_parser("windows").set_defaults(f=_windows)
    ww = sub.add_parser("window-width", help="launch period in days for a rocket budget (T1)")
    ww.add_argument("window"); ww.add_argument("--outdir", default="runs")
    ww.add_argument("--margins", default="0,25,50,100", help="m/s above the window's best direct launch")
    ww.add_argument("--json", action="store_true"); ww.set_defaults(f=_window_width)
    lp = sub.add_parser("loops", help="phasing loops before the lunar flyby, full model (T2)")
    lp.add_argument("window"); lp.add_argument("--outdir", default="runs")
    lp.add_argument("--loops", default="1,2,3", help="numbers of phasing revolutions to try")
    lp.add_argument("--step", type=float, default=1.0, help="launch-date step, days")
    lp.add_argument("--from", dest="from_file", help="optimize_<year>.json (default: stored Sarin window solution)")
    lp.add_argument("--gmat", metavar="CASES_JSON", help="GMAT check (T3) of every feasible case in a loops JSON")
    lp.add_argument("--gmat-outdir", default="gmat_loops")
    lp.add_argument("--json", action="store_true"); lp.set_defaults(f=_loops)
    pc = sub.add_parser("plane-change"); pc.add_argument("case", nargs="?")
    pc.add_argument("--gmat", action="store_true"); pc.add_argument("--cr3bp", action="store_true")
    pc.add_argument("--outdir", default="data/earthplane"); pc.add_argument("--gmat-outdir", default="earthplane_gmat")
    pc.set_defaults(f=_plane_change)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
