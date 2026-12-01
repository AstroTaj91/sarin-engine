"""Full-model optimisation (trust level T2) in one call.

    optimize("2043", "runs")

This chains the exact steps used for the Sarin window paper (sarin-window repo: fb_run.py,
fb_opt.py, fd_opt.py) so anyone can take a survey lead to a full-model result:

1. Seed: rebuild the best patched-conic lunar flyby from the survey grid and refine it with a
   Nelder-Mead pass in the Sun-Earth-Moon point-mass model (JPL DE442 via SPICE by default).
2. Optimise the flyby trajectory with SLSQP: perigee radius = 200 km parking orbit, lunar
   flyby altitude >= 100 km, parking-orbit inclination >= 28.5 deg (Cape Canaveral).
3. Optimise the best direct launch in the SAME model and constraints.
4. Report the saving, run the T2 acceptance checks, and write a GMAT-ready solution.

Outputs are JSON (no pickles), plus a provenance manifest.
"""
from __future__ import annotations

import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
from astropy.time import Time
import astropy.units as u
from scipy.optimize import minimize

from .core import DAY, J0, RE, muE, r0, vc
from . import ephem

# Acceptance thresholds for a T2 result (all must hold).
T2_STATIONARY_MS = 0.1          # a restarted optimiser may not improve the objective by more than this
T2_MAX_RESIDUAL_MS = 1.0        # correction still needed to reach Mars after optimisation
T2_PERIGEE_TOL_KM = 0.1         # perigee radius must equal the 200 km parking orbit
T2_MIN_FLYBY_ALT_KM = 100.0


def _jsonable(o):
    """Turn numpy scalars and arrays into plain Python so results always save."""
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def _iso_tdb(t_days: float) -> str:
    return (J0 + t_days * u.day).tdb.isot


def _date(t_days: float) -> str:
    return _iso_tdb(t_days)[:10]


def _survey_file(window: str, outdir: Path, progress) -> Path:
    f = outdir / f"w421_{window}.npz"
    if f.exists():
        return f
    from . import search421
    progress(f"No survey file for {window}; running the fast survey first.")
    cwd = os.getcwd()
    os.chdir(outdir)
    try:
        search421.run(window)
    finally:
        os.chdir(cwd)
    return f


def _seed(npz: Path):
    """Step 1: patched-conic seed and Nelder-Mead refinement (sarin-window fb_run.py)."""
    from .fb import (Bodies, HelioB, ephem as _e, objective, patched_init,
                     peri_state_from_patched)
    P = patched_init(str(npz))
    B = Bodies(P["t0"] - 10, P["t0"] + 20)
    Bh = HelioB(P["t0"], P["ta"] + 40)
    tp, pr, pv, alt = peri_state_from_patched(P, B)
    rM, vM = _e.moon_geo(tp)
    base = dict(tp=tp, pr=pr, pv=pv, ta=P["ta"], rM=rM[0], vM=vM[0])
    x0 = np.zeros(7)
    J0v = objective(x0, base, B, Bh)
    if J0v >= 50:  # seed failed to reach perigee/Moon; small grid over geometry (as in the paper)
        best = (50.0, x0)
        for a1 in np.linspace(-0.3, 0.3, 7):
            for a2 in np.linspace(-0.3, 0.3, 7):
                for g in (0.0, 0.2, -0.2):
                    x = np.array([0, a1, a2, 0, g, 0, 0.0])
                    J = objective(x, base, B, Bh)
                    if J < best[0]:
                        best = (J, x)
        J0v, x0 = best
    if J0v >= 50:
        raise RuntimeError("Could not seed a lunar flyby trajectory from the survey for this window.")
    res = minimize(objective, x0, args=(base, B, Bh), method="Nelder-Mead",
                   options=dict(maxiter=1500, xatol=1e-7, fatol=1e-6, adaptive=True))
    return P, B, Bh, base, res.x, float(alt)


def _converged(res, J_restart, J, label):
    """SLSQP's own success flag depends on the machine's numerics, so we also accept a stationary point:
    restarting the optimiser from the solution must not improve the objective by more than T2_STATIONARY_MS."""
    gain_ms = (J - J_restart) * 1000
    return {"label": label, "slsqp_success": bool(res.success), "slsqp_message": str(res.message),
            "restart_gain_ms": round(float(gain_ms), 4),
            "ok": bool(res.success or gain_ms <= T2_STATIONARY_MS)}


def _flyby_opt(base, B, Bh, x_seed, imin: float):
    """Step 2: SLSQP (sarin-window fb_opt.py): first with no inclination floor, then with it."""
    from .fb_opt import SC, solve
    z0 = x_seed / SC
    res = out = None
    for floor in (0.0, imin):
        res, out = solve(base, B, Bh, z0, floor)
        z0 = res.x
    info = {"label": "flyby", "slsqp_success": bool(res.success), "slsqp_message": str(res.message),
            "restart_gain_ms": None, "ok": bool(res.success)}
    if not res.success:
        res2, out2 = solve(base, B, Bh, res.x, imin)
        info = _converged(res, out2["J"], out["J"], "flyby")
        if out2["J"] < out["J"] and _feasible(out2, imin):
            res, out = res2, out2
    return res, out, info


def _feasible(o, imin):
    from .core import r0 as _r0
    return abs(o["rl"] - _r0) <= T2_PERIGEE_TOL_KM and o["h"] >= T2_MIN_FLYBY_ALT_KM - 1e-3 and o["i"] >= imin - 1e-3


def _direct_opt(window: str, imin: float):
    """Step 3: best direct launch in the same model (sarin-window fd_opt.py)."""
    from .baseline import min_direct_c3
    from .fd_opt import PD, direct_init
    from .fullmodel import Bodies, HelioB
    from .search421 import OPT
    seed = min_direct_c3(OPT[window], half_width_days=60)
    t0, tof = seed["launch_days_after_J0"], seed["tof_days"]
    b = direct_init(t0, tof)
    B = Bodies(t0 - 10, t0 + 20)
    Bh = HelioB(t0, b["ta"] + 60)
    pr = PD(b, B, Bh)

    def run(z0):
        return minimize(lambda z: pr.ev(z)["J"], z0, method="SLSQP",
                        constraints=[dict(type="ineq", fun=lambda z: pr.ev(z)["i"] - imin)],
                        options=dict(maxiter=200, ftol=1e-8, eps=1e-3))
    res = run(np.zeros(6))
    o = pr.ev(res.x)
    info = {"label": "direct", "slsqp_success": bool(res.success), "slsqp_message": str(res.message),
            "restart_gain_ms": None, "ok": bool(res.success)}
    if not res.success:
        res2 = run(res.x)
        o2 = pr.ev(res2.x)
        info = _converged(res, o2["J"], o["J"], "direct")
        if o2["J"] < o["J"] and o2["i"] >= imin - 1e-3:
            res, o = res2, o2
    return res, o, seed, info


def optimize(window: str, outdir: str | Path = "runs", imin: float = 28.5, progress=print) -> dict:
    """Run steps 1-4 for one window. Returns the result dict (also written to JSON)."""
    window = str(window)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        npz = _survey_file(window, out, progress)
        progress("Step 1/3: seeding the lunar flyby in the full model ...")
        P, B, Bh, base, x_seed, seed_alt = _seed(npz)
        progress("Step 2/3: optimising the flyby trajectory (SLSQP) ...")
        res_fb, o, conv_fb = _flyby_opt(base, B, Bh, x_seed, imin)
        progress("Step 3/3: optimising the best direct launch in the same model ...")
        res_d, od, dseed, conv_d = _direct_opt(window, imin)

    yl = np.asarray(o["yl"], float)
    solution = {
        "window": window,
        "tli_epoch_tdb": _iso_tdb(o["tl"]),
        "state_eme2000_km_kms": [float(v) for v in yl],
        "flyby_epoch_tdb": _iso_tdb(o["tf"]),
        "mars_arrival_tdb": _iso_tdb(o["ta"]),
        "flyby_altitude_km": float(o["h"]),
        "arrival_vinf_kms": float(o["varr"]),
        "departure_dv_kms": float(o["dvl"]),
        "escape_c3_after_flyby": float(o["C3"]),
        "parking_inclination_deg": float(o["i"]),
        "residual_correction_kms": float(o["corr"]),
    }
    checks = {
        "flyby_optimum_found": conv_fb["ok"],
        "direct_optimum_found": conv_d["ok"],
        "perigee_is_parking_orbit": bool(abs(o["rl"] - r0) <= T2_PERIGEE_TOL_KM),
        "flyby_altitude_ok": bool(o["h"] >= T2_MIN_FLYBY_ALT_KM - 1e-3),
        "inclination_ok": bool(o["i"] >= imin - 1e-3 and od["i"] >= imin - 1e-3),
        "flyby_residual_ok": bool(o["corr"] * 1000 <= T2_MAX_RESIDUAL_MS),
        "direct_residual_ok": bool(od["corr"] * 1000 <= T2_MAX_RESIDUAL_MS),
    }
    saving_ms = (od["J"] - o["J"]) * 1000
    c3_eq = (o["J"] + vc) ** 2 - 2 * muE / r0      # launch C3 a direct launch would need for the same burn
    c3_direct = (od["J"] + vc) ** 2 - 2 * muE / r0
    result = {
        "window": window,
        "trust_level": "T2" if all(checks.values()) else "T1",
        "model": f"Sun, Earth, Moon, Mars point masses; {ephem.LABEL}; impulsive burn from a 200 km circular parking orbit",
        "constraints": {"parking_orbit_alt_km": 200.0, "min_flyby_alt_km": T2_MIN_FLYBY_ALT_KM, "min_inclination_deg": imin},
        "moon": {
            "launch_date": _date(o["tl"]), "flyby_date": _date(o["tf"]), "arrival_date": _date(o["ta"]),
            "departure_dv_ms": round(o["dvl"] * 1000, 1), "total_dv_ms": round(o["J"] * 1000, 1),
            "c3_equivalent": round(float(c3_eq), 3), "flyby_altitude_km": round(float(o["h"]), 1),
            "arrival_vinf_kms": round(float(o["varr"]), 3), "inclination_deg": round(float(o["i"]), 2),
            "residual_ms": round(o["corr"] * 1000, 3),
        },
        "direct": {
            "launch_date": _date(od["t"]), "arrival_date": _date(od["ta"]),
            "departure_dv_ms": round(od["dvl"] * 1000, 1), "total_dv_ms": round(od["J"] * 1000, 1),
            "c3": round(float(c3_direct), 3), "arrival_vinf_kms": round(float(od["varr"]), 3),
            "inclination_deg": round(float(od["i"]), 2), "residual_ms": round(od["corr"] * 1000, 3),
            "seed": {"launch_days_after_J0": dseed["launch_days_after_J0"], "tof_days": dseed["tof_days"]},
        },
        "saving_ms": round(float(saving_ms), 1),
        "c3_reduction_pct": round(float((1 - c3_eq / c3_direct) * 100), 1),
        "t2_checks": checks,
        "optimiser": {"flyby": conv_fb, "direct": conv_d},
        "solution_for_gmat": solution,
        "runtime_s": round(time.time() - t_start),
    }
    f = out / f"optimize_{window}.json"
    f.write_text(json.dumps(result, indent=2, default=_jsonable))
    from .provenance import write_manifest
    write_manifest(out / f"optimize_{window}.manifest.json", command="optimize",
                   args={"window": window, "imin": imin}, outputs=[f, npz])
    return result


def summarise(r: dict) -> str:
    m, d = r["moon"], r["direct"]
    lines = [
        f"Mars window {r['window']}, full model (trust level {r['trust_level']})",
        f"  Best direct launch:     {d['launch_date']}, burn {d['total_dv_ms']:.0f} m/s (C3 {d['c3']:.2f})",
        f"  Best with a Moon flyby: {m['launch_date']}, flyby {m['flyby_date']} at {m['flyby_altitude_km']:.0f} km, "
        f"burn {m['total_dv_ms']:.0f} m/s (C3-equivalent {m['c3_equivalent']:.2f})",
    ]
    if r["saving_ms"] > 1:
        lines.append(f"  The Moon saves {r['saving_ms']:.0f} m/s ({r['c3_reduction_pct']:.0f}% less launch energy).")
    else:
        lines.append("  The Moon does not help in this window in the full model. That is a result too.")
    failed = [k for k, ok in r["t2_checks"].items() if not ok]
    if failed:
        lines.append("  NOT a T2 result yet. Failed checks: " + ", ".join(failed))
    else:
        lines.append("  All T2 checks pass. Next: the independent check in GMAT "
                     f"(`sarin verify --from runs/optimize_{r['window']}.json`).")
    return "\n".join(lines)
