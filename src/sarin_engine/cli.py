"""Command line: `sarin <command>`.

    sarin doctor                 check install, optional GMAT, optional keys (never prints key values)
    sarin baseline               reproduce NASA handbook direct-launch minima (gate for every campaign)
    sarin gmat-script 2035       write the GMAT verification script for a Sarin window
    sarin verify 2035 [--all]    run the GMAT check headless (needs GMAT_ROOT + gmat-run)
    sarin survey 2035            patched-conic lunar-assist survey for one window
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
    from .gmat import solutions, verify
    from .provenance import write_manifest
    wins = list(solutions()) if a.all else [a.window]
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    results, ok = {}, True
    for w in wins:
        try:
            c = verify(w, out)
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
    write_manifest(out / "manifest.json", command="verify", args=vars(a), outputs=[out / "summary.json"])
    return 0 if ok else 1


def _survey(a) -> int:
    from . import search421
    os.makedirs(a.outdir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(a.outdir)
    try:
        search421.run(a.window)
    finally:
        os.chdir(cwd)
    print(f"wrote {a.outdir}/w421_{a.window}.npz")
    print(summarise(os.path.join(a.outdir, f"w421_{a.window}.npz"), a.window))
    return 0


def summarise(path: str, window: str) -> str:
    """Plain-language result of a fast survey (trust level T1: patched conics, not yet full model or GMAT)."""
    import numpy as np
    from .core import dv_leo, muE, r0, vc
    z = np.load(path)
    c3_direct = float(np.min(z["C3d"]))
    dv_direct = float(dv_leo(c3_direct))
    dv_moon = float(np.min(z["best"]))
    c3_equiv = (dv_moon + vc) ** 2 - 2 * muE / r0
    saved = (dv_direct - dv_moon) * 1000
    lines = [
        f"Mars window {window}, fast survey (trust level T1)",
        f"  Best direct launch:      C3 {c3_direct:5.2f} km^2/s^2, burn from Earth orbit {dv_direct*1000:6.0f} m/s",
        f"  Best with a Moon flyby:  C3 {c3_equiv:5.2f} km^2/s^2 equivalent, burn {dv_moon*1000:6.0f} m/s",
    ]
    if saved > 1:
        lines.append(f"  The Moon saves about {saved:.0f} m/s ({(1 - c3_equiv / c3_direct) * 100:.0f}% less launch energy).")
        lines.append("  Next: check it in the full model and in GMAT before you call it a result.")
    else:
        lines.append("  The Moon does not help in this window. That is a result too: write it down.")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="sarin", description="The Sarin Engine")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(f=_doctor)
    b = sub.add_parser("baseline"); b.add_argument("--tol", type=float, default=0.15); b.set_defaults(f=_baseline)
    g = sub.add_parser("gmat-script"); g.add_argument("window"); g.add_argument("--out"); g.set_defaults(f=_gmat_script)
    v = sub.add_parser("verify"); v.add_argument("window", nargs="?", default="2035")
    v.add_argument("--all", action="store_true"); v.add_argument("--outdir", default="gmat_runs"); v.set_defaults(f=_verify)
    s = sub.add_parser("survey"); s.add_argument("window"); s.add_argument("--outdir", default="runs"); s.set_defaults(f=_survey)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
