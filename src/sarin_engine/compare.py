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
            try:
                z, s, okk, m = dp.solve(z, t_fixed=tf)
            except Exception as e:      # a solve that wanders off the ephemeris counts as a failed date
                rows.append({"launch_date": _iso(tf)[:10], "offset_days": direction * k * step, "total_dv_ms": None,
                             "departure_dv_ms": None, "correction_ms": None, "inclination_deg": None, "feasible": False,
                             "message": f"{type(e).__name__}: {str(e)[:120]}"})
                progress(f"  direct {_iso(tf)[:10]} ({direction*k*step:+d} d): FAILED ({type(e).__name__})")
                continue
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


def _cal(d):
    return np.datetime64(d[:10])


def _days_under(points, budget_ms):
    """Launch dates (1-day calendar) whose cost is within budget, from (date, cost) points."""
    return sorted({d[:10] for d, c in points if c is not None and c <= budget_ms + 1e-9})


def interp_days(curve, budget_ms):
    """Interpolated length (days) of a sampled cost curve [(date, cost)] under the budget, and the
    calendar dates it covers (each day whose midpoint is under the interpolated curve)."""
    from .window_width import _interp_width
    pts = sorted((float((_cal(d) - np.datetime64("2035-01-01")) / np.timedelta64(1, "D")), c) for d, c in curve)
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts])
    width = _interp_width(x, y, budget_ms)
    grid = np.arange(np.floor(x.min()), np.ceil(x.max()) + 1)
    cov = [str(np.datetime64("2035-01-01") + np.timedelta64(int(g), "D")) for g in grid if np.interp(g, x, y) <= budget_ms + 1e-9]
    return float(width), cov


def summarise_comparison(direct_curve, direct_optimum_ms, direct_loop_sets, flyby_points, flyby_total_ms,
                         margin_ms=BUDGET_MARGIN_MS) -> dict:
    """Launch days per option at three rocket budgets (protocol 1b).

    direct_curve: [(date, total m/s)] direct launch, no loops, on fixed dates (interpolated between points)
    direct_optimum_ms: the refined direct optimum (sets budgets B2 and B3)
    direct_loop_sets: list of (anchor_total_ms, loops_json) - loops in front of a direct departure on that anchor date
    flyby_points: [(date, total m/s)] Moon flyby with loops, plus the no-loop departure date itself
    """
    budgets = {"B1_flyby_opt_plus_50": flyby_total_ms + margin_ms, "B2_direct_opt": direct_optimum_ms,
               "B3_direct_opt_plus_50": direct_optimum_ms + margin_ms}
    dl = []
    for anchor_ms, lj in direct_loop_sets:
        dl.append((lj["source_solution"]["departure_epoch_tdb"][:10], anchor_ms))
        dl += [(r["launch_date"], anchor_ms + r["extra_dv_ms"]) for r in lj["rows"]
               if r["feasible"] and not r.get("flag_investigate")]
    out = {"direct_optimum_ms": round(direct_optimum_ms, 2), "flyby_total_ms": round(flyby_total_ms, 2),
           "saving_ms": round(direct_optimum_ms - flyby_total_ms, 2), "budgets_ms": {k: round(v, 2) for k, v in budgets.items()},
           "counting": "direct_no_loops: interpolated length of the fixed-date curve, and the calendar days under it; "
                       "other options: number of launch dates (1-day grid where run) within budget; "
                       "any_option: union of calendar days", "by_budget": {}}
    for name, B in budgets.items():
        w, dn_days = interp_days(direct_curve, B)
        dl_days = _days_under(dl, B); fl_days = _days_under(flyby_points, B)
        fn_days = _days_under([flyby_points[-1]], B)
        res = {"direct_no_loops": {"days_interpolated": round(w, 2), "calendar_days": len(dn_days),
                                   "earliest": dn_days[0] if dn_days else None, "latest": dn_days[-1] if dn_days else None},
               "direct_with_loops": {"dates": len(dl_days), "earliest": dl_days[0] if dl_days else None, "latest": dl_days[-1] if dl_days else None},
               "flyby_no_loops": {"dates": len(fn_days)},
               "flyby_with_loops": {"dates": len(fl_days), "earliest": fl_days[0] if fl_days else None, "latest": fl_days[-1] if fl_days else None}}
        direct_any = set(dn_days) | set(dl_days)
        res["any_direct_days"] = len(direct_any)
        res["any_option_days"] = len(direct_any | set(fl_days))
        res["flyby_only_days"] = sorted(set(fl_days) - direct_any)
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


def direct_scan(window: str, dates_days, z_start=None, progress=print, dp=None):
    """Direct launch with the launch epoch fixed at each date in `dates_days` (engine days), solved in
    the order given, each warm-started from the previous one. Returns rows and the solutions."""
    dp = dp or DirectProblem(window, span_days=30)
    z = z_start if z_start is not None else dp.solve()[0]
    rows = []
    for td in dates_days:
        try:
            z, s, ok, m = dp.solve(z, t_fixed=float(td))
        except Exception as e:          # off the ephemeris: a failed date, keep the previous warm start
            progress(f"  direct fixed {_iso(float(td))[:16]}: FAILED ({type(e).__name__})")
            continue
        rows.append({"launch_epoch_tdb": s["tli_epoch_tdb"], "total_dv_ms": round(s["total_dv_kms"] * 1000, 3),
                     "inclination_deg": round(s["parking_inclination_deg"], 3), "mars_arrival_tdb": s["mars_arrival_tdb"][:10],
                     "feasible": ok, "solution": s})
        progress(f"  direct fixed {s['tli_epoch_tdb'][:16]}: {s['total_dv_kms']*1000:.2f} m/s, incl {s['parking_inclination_deg']:.2f}, "
                 f"arrive {s['mars_arrival_tdb'][:10]} {'OK' if ok else 'NOT ok'}")
    return rows, dp


def refine_direct_optimum(window: str, center_days: float, half_width=3.5, step=0.5, progress=print) -> dict:
    """Phase 1b protocol change 2 (as corrected after the Fable 5.2 Phase 1b audit): the optimiser cannot move
    the launch epoch (its gradient is scaled away), so the direct optimum is found by a fixed-epoch scan at
    `step` days around `center_days`, swept outward in both directions from the centre, keeping the
    lowest feasible total. Returns the scan and the best solution."""
    dp = DirectProblem(window, span_days=30)
    z0, s0, ok0, _ = dp.solve()
    up = np.arange(center_days, center_days + half_width + 1e-9, step)
    down = np.arange(center_days, center_days - half_width - 1e-9, -step)
    z_c = dp.solve(z0, t_fixed=float(center_days))[0]
    rows_up, _ = direct_scan(window, up, z_c, progress, dp)
    rows_dn, _ = direct_scan(window, down, z_c, progress, dp)
    rows = sorted([r for r in rows_up + rows_dn], key=lambda r: r["launch_epoch_tdb"])
    feas = [r for r in rows if r["feasible"]]
    best = min(feas, key=lambda r: r["total_dv_ms"])
    return {"window": str(window), "step_days": step, "rows": [{k: v for k, v in r.items() if k != "solution"} for r in rows],
            "best": best["solution"], "survey_seed_optimum_ms": round(s0["total_dv_kms"] * 1000, 3)}


def launch_window(points, budget_ms, max_unsampled_gap_days=1):
    """Launch window at a rocket budget from sampled (date, total m/s[, label]) points (Phase 1c).

    The lowest cost on each calendar date is kept. A window is a run of dates within budget, broken by a
    sampled date over budget or by a gap of more than `max_unsampled_gap_days` unsampled dates (a 2-day grid
    leaves one). The widest window is returned (ties: the one with the cheaper best date). A cost of inf marks a
    date that was solved and failed or was flagged: it is sampled and over any budget, so no window bridges it.
    Costs are compared with the budget to 0.005 m/s, the rounding of the saved totals. Returns the window's earliest and
    latest dates, its calendar span, the sampled dates inside it and the unsampled dates it bridges.
    """
    best = {}
    for p in points:
        d, c = p[0][:10], p[1]
        if c is not None and (d not in best or c < best[d][0]):
            best[d] = (c, p[2] if len(p) > 2 else None)
    if not best:
        return {"span_days": 0, "earliest": None, "latest": None, "sampled_days": 0, "bridged": [], "labels": {}}
    days = sorted(best)
    t = {d: int((np.datetime64(d) - np.datetime64(days[0])) / np.timedelta64(1, "D")) for d in days}
    ok = [d for d in days if best[d][0] <= budget_ms + 0.005]
    if not ok:
        return {"span_days": 0, "earliest": None, "latest": None, "sampled_days": 0, "bridged": [], "labels": {}}
    runs, cur = [], [ok[0]]          # runs of in-budget dates not broken by a sampled over-budget date or a long gap
    for a, b in zip(ok[:-1], ok[1:]):
        broken = days.index(b) != days.index(a) + 1 or t[b] - t[a] - 1 > max_unsampled_gap_days
        if broken:
            runs.append(cur); cur = [b]
        else:
            cur.append(b)
    runs.append(cur)
    # the widest window; a tie goes to the one with the cheaper best date
    run = max(runs, key=lambda r: (t[r[-1]] - t[r[0]], -min(best[d][0] for d in r)))
    lo, hi = days.index(run[0]), days.index(run[-1])
    d0 = min(run, key=lambda d: best[d][0])
    inside = days[lo:hi + 1]
    span = t[days[hi]] - t[days[lo]] + 1
    bridged = [str(np.datetime64(days[0]) + np.timedelta64(k, "D")) for k in range(t[days[lo]], t[days[hi]] + 1)
               if str(np.datetime64(days[0]) + np.timedelta64(k, "D")) not in best]
    labels = {}
    for d in inside:
        labels[best[d][1]] = labels.get(best[d][1], 0) + 1
    return {"span_days": span, "earliest": days[lo], "latest": days[hi], "sampled_days": len(inside),
            "bridged": bridged, "labels": labels, "cheapest": {"date": d0, "total_ms": round(best[d0][0], 2)}}
