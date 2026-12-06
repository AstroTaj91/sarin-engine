"""Phase 1b: direct launch vs Moon flyby, each with and without phasing loops (T2).

See docs/protocols/phase1b_direct_loops.md. Everything here reuses the engine's own models:
`fd_opt` for the direct launch, `loops` for the phasing loops, the stored Sarin-window solution
for the Moon flyby.
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from .core import DAY, J0, r0, vc

BUDGET_MARGIN_MS = 50.0


def _iso(t_days):
    import astropy.units as u
    return (J0 + float(t_days) * u.day).tdb.isot


class DirectProblem:
    """The engine's direct-launch problem (fd_opt.PD), with an optional fixed launch epoch."""

    def __init__(self, window: str, span_days: float = 25.0):
        from .baseline import min_direct_c3
        from .fd_opt import PD, direct_init
        from .fullmodel import Bodies, HelioB
        from .search421 import OPT
        seed = min_direct_c3(OPT[str(window)], half_width_days=60)
        t0, tof = seed["launch_days_after_J0"], seed["tof_days"]
        self.b = direct_init(t0, tof)
        self.B = Bodies(t0 - span_days - 5, t0 + span_days + 10)
        self.Bh = HelioB(t0 - span_days - 5, self.b["ta"] + span_days + 60)
        self.pr = PD(self.b, self.B, self.Bh)
        self.seed = seed

    def solve(self, z0=None, t_fixed=None, imin=28.5, maxiter=200):
        from .fd_opt import unpack_d
        z0 = np.zeros(6) if z0 is None else np.asarray(z0, float).copy()
        if t_fixed is None:
            f = lambda z: self.pr.ev(z)["J"]
            con = [dict(type="ineq", fun=lambda z: self.pr.ev(z)["i"] - imin)]
            res = minimize(f, z0, method="SLSQP", constraints=con, options=dict(maxiter=maxiter, ftol=1e-8, eps=1e-3))
            z = res.x
        else:
            z_t = (t_fixed - self.b["t0"]) / 0.01          # fd_opt scales the launch shift by 0.01 day
            full = lambda y: np.r_[z_t, y]
            f = lambda y: self.pr.ev(full(y))["J"]
            con = [dict(type="ineq", fun=lambda y: self.pr.ev(full(y))["i"] - imin)]
            res = minimize(f, z0[1:], method="SLSQP", constraints=con, options=dict(maxiter=maxiter, ftol=1e-8, eps=1e-3))
            z = full(res.x)
        o = self.pr.ev(z)
        t, r, v, ta = unpack_d(z, self.b)
        sol = {"tli_epoch_tdb": _iso(t), "state_eme2000_km_kms": [float(x) for x in np.r_[r, v]],
               "departure_dv_kms": float(o["dvl"]), "residual_correction_kms": float(o["corr"]),
               "total_dv_kms": float(o["J"]), "mars_arrival_tdb": _iso(ta), "parking_inclination_deg": float(o["i"]),
               "arrival_vinf_kms": float(o["varr"])}
        ok = bool(res.success and o["i"] >= imin - 1e-3)
        return z, sol, ok, str(res.message)


def direct_family(window: str, outdir, half_width=20, step=2, progress=print) -> dict:
    """Direct optimum, then the direct launch on fixed dates around it (no loops)."""
    dp = DirectProblem(window, span_days=half_width + 5)
    z_opt, sol_opt, ok, msg = dp.solve()
    if not ok:                                     # one restart, as `sarin optimize` does
        z2, s2, ok2, msg2 = dp.solve(z_opt)
        if s2["total_dv_kms"] < sol_opt["total_dv_kms"]:
            z_opt, sol_opt, ok, msg = z2, s2, ok2, msg2
    progress(f"  direct optimum {sol_opt['tli_epoch_tdb'][:10]}: total {sol_opt['total_dv_kms']*1000:.1f} m/s "
             f"(departure {sol_opt['departure_dv_kms']*1000:.1f}, correction {sol_opt['residual_correction_kms']*1000:.2f}) [{msg}]")
    from .loops import _days
    t_opt = _days(sol_opt["tli_epoch_tdb"])
    rows = []
    for direction in (-1, 1):
        z = z_opt
        for k in range(1, half_width // step + 1):
            tf = t_opt + direction * k * step
            t0 = time.time()
            z, s, okk, m = dp.solve(z, t_fixed=tf)
            rows.append({"launch_date": s["tli_epoch_tdb"][:10], "offset_days": direction * k * step,
                         "total_dv_ms": round(s["total_dv_kms"] * 1000, 2), "departure_dv_ms": round(s["departure_dv_kms"] * 1000, 2),
                         "correction_ms": round(s["residual_correction_kms"] * 1000, 3),
                         "inclination_deg": round(s["parking_inclination_deg"], 3), "feasible": okk, "message": m})
            progress(f"  direct {s['tli_epoch_tdb'][:10]} ({direction*k*step:+d} d): total {s['total_dv_kms']*1000:.1f} m/s "
                     f"corr {s['residual_correction_kms']*1000:.2f} {'OK' if okk else 'NOT ok'} ({time.time()-t0:.0f} s)")
    rows.append({"launch_date": sol_opt["tli_epoch_tdb"][:10], "offset_days": 0,
                 "total_dv_ms": round(sol_opt["total_dv_kms"] * 1000, 2), "departure_dv_ms": round(sol_opt["departure_dv_kms"] * 1000, 2),
                 "correction_ms": round(sol_opt["residual_correction_kms"] * 1000, 3),
                 "inclination_deg": round(sol_opt["parking_inclination_deg"], 3), "feasible": ok, "message": msg})
    rows.sort(key=lambda r: r["offset_days"])
    out = {"window": str(window), "trust_level": "T2", "optimum": sol_opt, "rows": rows, "step_days": step}
    Path(outdir).mkdir(parents=True, exist_ok=True)
    f = Path(outdir) / f"direct_family_{window}.json"
    f.write_text(json.dumps(out, indent=2))
    (Path(outdir) / f"direct_solution_{window}.json").write_text(json.dumps(sol_opt, indent=2))
    return out


def count_days(dates_costs, budget_ms, weight=1.0):
    ok = [d for d, c in dates_costs if c is not None and c <= budget_ms + 1e-9]
    return len(ok) * weight, (min(ok) if ok else None), (max(ok) if ok else None)


def summarise_comparison(direct_fam: dict, direct_loops: dict, flyby_loops: dict, flyby_total_ms: float) -> dict:
    d_opt = direct_fam["optimum"]["total_dv_kms"] * 1000
    budgets = {"B1_flyby_opt_plus_50": flyby_total_ms + BUDGET_MARGIN_MS,
               "B2_direct_opt": d_opt,
               "B3_direct_opt_plus_50": d_opt + BUDGET_MARGIN_MS}
    dn = [(r["launch_date"], r["total_dv_ms"]) for r in direct_fam["rows"] if r["feasible"]]
    dl = [(r["launch_date"], d_opt + r["extra_dv_ms"]) for r in direct_loops["rows"]
          if r["feasible"] and not r.get("flag_investigate")]
    dl.append((direct_fam["optimum"]["tli_epoch_tdb"][:10], d_opt))
    fl = [(r["launch_date"], flyby_total_ms + r["extra_dv_ms"]) for r in flyby_loops["rows"]
          if r["feasible"] and not r.get("flag_investigate")]
    fl.append((flyby_loops["source_solution"]["departure_epoch_tdb"][:10], flyby_total_ms))
    fn = [(flyby_loops["source_solution"]["departure_epoch_tdb"][:10], flyby_total_ms)]
    out = {"direct_optimum_ms": round(d_opt, 1), "flyby_total_ms": round(flyby_total_ms, 1),
           "saving_ms": round(d_opt - flyby_total_ms, 1), "budgets_ms": {k: round(v, 1) for k, v in budgets.items()}, "by_budget": {}}
    step = direct_fam["step_days"]
    for name, B in budgets.items():
        res = {}
        for opt, dc, w in (("direct_no_loops", dn, step), ("direct_with_loops", dl, 1.0),
                           ("flyby_no_loops", fn, 1.0), ("flyby_with_loops", fl, 1.0)):
            n, a, b = count_days(dc, B, w)
            res[opt] = {"days": n, "earliest": a, "latest": b}
        # any of the four, on a common 1-day calendar (direct no-loop points stand for `step` days each)
        cal = set()
        for d, c in dl + fl + fn:
            if c <= B + 1e-9:
                cal.add(d)
        for d, c in dn:
            if c <= B + 1e-9:
                base = np.datetime64(d)
                for k in range(int(step)):
                    cal.add(str(base + np.timedelta64(k - int(step) // 2, "D")))
        res["any_option_days"] = len(cal)
        out["by_budget"][name] = res
    return out


def out_of_plane_check(windows=("2035", "2037", "2039", "2041")) -> dict:
    """Angle between the post-flyby escape direction and the Moon's orbit plane (Oliveira 2017)."""
    from scipy.integrate import solve_ivp
    from .fullmodel import Bodies, geo_rhs
    from .gmat import solutions
    from .loops import _days
    out = {}
    for w in windows:
        s = solutions()[w]
        t0, tf = _days(s["tli_epoch_tdb"]), _days(s["flyby_epoch_tdb"])
        B = Bodies(t0 - 1, t0 + 8); f = geo_rhs(B)
        y = solve_ivp(f, (t0 * DAY, (t0 + 6) * DAY), np.asarray(s["state_eme2000_km_kms"], float),
                      method="DOP853", rtol=1e-11, atol=1e-6).y[:, -1]
        v = y[3:] / np.linalg.norm(y[3:])
        rm = B.m(np.array([tf]))[0]
        vm = (B.m(np.array([tf + 1e-3]))[0] - B.m(np.array([tf - 1e-3]))[0]) / (2e-3 * DAY)
        n = np.cross(rm, vm); n /= np.linalg.norm(n)
        ang = float(np.degrees(np.arcsin(abs(v @ n))))
        out[w] = {"angle_to_moon_orbit_plane_deg": round(ang, 2), "oliveira_limit_deg": round(float(np.degrees(0.35)), 1),
                  "inside_limit": bool(ang <= np.degrees(0.35)), "earth_distance_after_6d_km": round(float(np.linalg.norm(y[:3])))}
    return out
