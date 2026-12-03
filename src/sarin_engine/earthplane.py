"""Earth-orbit plane changes with one lunar flyby (GEO and retrograde GEO).

Credit: the comparison this module makes (lunar gravity assist versus Hohmann and bi-elliptic
transfers with plane change, for geostationary and retrograde final orbits) is the subject of
Jah, Potterveld, Rustick & Madler (1999), "Use of Lunar Gravity Assists for Earth Orbit Plane
Changes, Part I", AAS 99-107. The technique flew on AsiaSat-3/HGS-1 (1998). Benchmarks come from
Choi et al. (2021, J. Astronaut. Sci., Table 6) and He, Ma & Li (2021, Sci. Rep.). See
data/earthplane/PROTOCOL.md.

Model (same as the engine's T2 near-Earth phase): Earth point mass plus Moon and Sun as third
bodies, positions from JPL DE442 through SPICE. Two impulses: tangential translunar burn from a
circular LEO, one lunar flyby, one burn at the first Earth perigee after the flyby onto the circular
target orbit.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import minimize, minimize_scalar

from .core import muE, muM, RE, RM, DAY, J0
from . import ephem
from .fullmodel import Bodies, geo_rhs

R_GEO = 42164.17          # km
MIN_PERILUNE_ALT = 100.0  # km

CASES = {
    "GEO-28.5": dict(alt=185.0, inc=28.5, target=0.0),
    "GEO-50": dict(alt=250.0, inc=50.0, target=0.0),
    "GEO-51.6": dict(alt=200.0, inc=51.6, target=0.0),
    "GEO-80": dict(alt=300.0, inc=80.0, target=0.0),
    "RGEO-28.5": dict(alt=167.0, inc=28.5, target=180.0),
}

# Published values (m/s) the cases are compared with; see PROTOCOL.md.
BENCHMARKS = {
    "GEO-50": dict(source="Graziani (as tabulated by Choi et al. 2021)", tli=3109, geoim=1123,
                   also="Circi: TLI 3103-3109, GEOIM 1104-1152 (seasonal)"),
    "GEO-51.6": dict(source="Ocampo, AsiaSat-3/HGS-1 study (as tabulated by Choi et al. 2021)",
                     tli=3106, geoim=1140),
    "GEO-80": dict(source="Choi et al. 2021, Table 6 (eight paths)", tli=(3102, 3115), geoim=(1087, 1165)),
    "RGEO-28.5": dict(source="He, Ma & Li 2021, planar CR3BP from an equatorial LEO", total=4250.9),
}


# ---------------------------------------------------------------- analytic baselines (two-body)

def _vc(r):
    return np.sqrt(muE / r)


def hohmann_plane_change(r1, r2, di_deg):
    """Hohmann transfer with the plane change split optimally between its two burns (km/s)."""
    di = np.radians(di_deg)
    a = (r1 + r2) / 2
    v1, v2 = _vc(r1), _vc(r2)
    vp, va = np.sqrt(muE * (2 / r1 - 1 / a)), np.sqrt(muE * (2 / r2 - 1 / a))

    def tot(x):
        return (np.sqrt(v1**2 + vp**2 - 2 * v1 * vp * np.cos(x)) +
                np.sqrt(va**2 + v2**2 - 2 * va * v2 * np.cos(di - x)))
    res = minimize_scalar(tot, bounds=(0, di), method="bounded", options=dict(xatol=1e-10)) if di > 0 else None
    best = min([tot(0.0), tot(di)] + ([res.fun] if res is not None else []))
    return dict(total=float(best), all_at_apogee=float(tot(0.0)),
                split_deg_at_departure=float(np.degrees(res.x)) if res is not None else 0.0)


def bielliptic_plane_change(r1, r2, di_deg, rb_max=400000.0):
    """Bi-elliptic transfer r1 -> rb -> r2 with the plane change split over its three burns,
    optimised over rb <= rb_max and the split (km/s). Also returns the bi-parabolic limit."""
    di = np.radians(di_deg)
    v1, v2 = _vc(r1), _vc(r2)

    def burns(rb, a1, a3):
        A1, A2 = (r1 + rb) / 2, (r2 + rb) / 2
        p1 = np.sqrt(muE * (2 / r1 - 1 / A1)); b1 = np.sqrt(muE * (2 / rb - 1 / A1))
        b2 = np.sqrt(muE * (2 / rb - 1 / A2)); p2 = np.sqrt(muE * (2 / r2 - 1 / A2))
        a2 = di - a1 - a3
        d1 = np.sqrt(v1**2 + p1**2 - 2 * v1 * p1 * np.cos(a1))
        d2 = np.sqrt(b1**2 + b2**2 - 2 * b1 * b2 * np.cos(a2))
        d3 = np.sqrt(p2**2 + v2**2 - 2 * p2 * v2 * np.cos(a3))
        return d1 + d2 + d3

    best = (np.inf, None)
    for rb in np.geomspace(max(r1, r2) * 1.01, rb_max, 120):
        res = minimize(lambda x: burns(rb, x[0], x[1]), [0.0, 0.0], method="L-BFGS-B",
                       bounds=[(0, di), (0, di)])
        if res.fun < best[0] and res.x.sum() <= di + 1e-9:
            best = (float(res.fun), float(rb))
    biparabolic = (np.sqrt(2) - 1) * (v1 + v2)
    return dict(total=best[0], rb_km=best[1], biparabolic=float(biparabolic))


# ---------------------------------------------------------------- lunar flyby transfer (DE442)

def leo_state(r0, inc_deg, raan, u, dv1):
    """Position and velocity just after a tangential prograde burn dv1 (km/s) on a circular LEO."""
    i = np.radians(inc_deg)
    P = np.array([np.cos(raan), np.sin(raan), 0.0])
    Q = np.array([-np.cos(i) * np.sin(raan), np.cos(i) * np.cos(raan), np.sin(i)])
    r = r0 * (np.cos(u) * P + np.sin(u) * Q)
    v = (_vc(r0) + dv1) * (-np.sin(u) * P + np.cos(u) * Q)
    return r, v


class Transfer:
    """Propagates trajectories that start near epoch t_ref (days since J0)."""

    def __init__(self, t_ref, span=(-3.0, 30.0)):
        self.B = Bodies(t_ref + span[0], t_ref + span[1])
        self.rhs = geo_rhs(self.B)
        self.t_ref = t_ref

    def fly(self, t0, r, v, t_max_days=20.0, min_days=2.0, dense=False):
        """Coast to the first Earth perigee after min_days. Returns None if it hits the Moon or
        finds no perigee."""
        B = self.B
        if not (np.isfinite(t0) and np.all(np.isfinite(r)) and np.all(np.isfinite(v))):
            return None

        def ev_perigee(t, y):
            return (y[:3] @ y[3:]) if t > min_days * DAY else 1.0
        ev_perigee.terminal = True
        ev_perigee.direction = 1.0

        def ev_moon(t, y):
            return np.linalg.norm(y[:3] - B.m(t0 + t / DAY)) - RM
        ev_moon.terminal = True

        def ev_earth(t, y):
            return np.linalg.norm(y[:3]) - RE
        ev_earth.terminal = True

        s = solve_ivp(_shift(self.rhs, t0), (0, t_max_days * DAY), np.concatenate([r, v]), method="DOP853",
                      rtol=1e-12, atol=1e-6, events=[ev_perigee, ev_moon, ev_earth], dense_output=True)
        if s.t_events[1].size or s.t_events[2].size or not s.t_events[0].size:
            return None
        tp = s.t_events[0][0]
        yp = s.sol(tp)
        tt = np.linspace(0, tp, 30000)
        Y = s.sol(tt)
        dm = np.linalg.norm(Y[:3].T - B.m(t0 + tt / DAY), axis=1)
        k = int(np.argmin(dm))
        # refine closest approach
        from scipy.optimize import minimize_scalar as ms
        lo, hi = tt[max(k - 1, 0)], tt[min(k + 1, len(tt) - 1)]
        f = lambda t: np.linalg.norm(s.sol(t)[:3] - B.m(t0 + t / DAY))
        rr = ms(f, bounds=(lo, hi), method="bounded", options=dict(xatol=1e-3))
        rp, vp = yp[:3], yp[3:]
        h = np.cross(rp, vp)
        hh = h / np.linalg.norm(h)
        inc = float(np.degrees(np.arccos(np.clip(hh[2], -1, 1))))
        out = dict(t_perigee=t0 + tp / DAY, rp=float(np.linalg.norm(rp)), vp=float(np.linalg.norm(vp)),
                   inc=inc, hx=float(hh[0]), hy=float(hh[1]), r_perigee=rp, v_perigee=vp,
                   t_perilune=t0 + rr.x / DAY,
                   perilune_alt=float(rr.fun - RM))
        if dense:
            out["sol"] = s
        return out


def _shift(rhs, t0):
    # fullmodel.geo_rhs takes absolute time in seconds since J0
    return lambda t, y: rhs(t0 * DAY + t, y)


def insertion_dv(res, target_deg):
    """Burn at perigee onto the circular orbit of radius R_GEO in the equatorial plane, prograde
    (target 0) or retrograde (target 180), measured as a vector difference."""
    r, v = res["r_perigee"], res["v_perigee"]
    rh = r / np.linalg.norm(r)
    z = np.array([0.0, 0.0, 1.0 if target_deg < 90 else -1.0])
    t = np.cross(z, rh)
    t /= np.linalg.norm(t)
    vcirc = np.sqrt(muE / np.linalg.norm(r)) * t
    return float(np.linalg.norm(vcirc - v))


def moon_equator_crossings(t_start, t_end, step=0.05):
    """Times (days since J0) when the Moon's geocentric declination crosses zero."""
    ts = np.arange(t_start, t_end, step)
    z = ephem.moon_geo(ts)[0][:, 2]
    out = []
    for k in np.where(np.sign(z[:-1]) != np.sign(z[1:]))[0]:
        from scipy.optimize import brentq
        out.append(brentq(lambda t: ephem.moon_geo(t)[0][0, 2], ts[k], ts[k + 1], xtol=1e-9))
    return out


def seed(case, t_flyby, tof_out=4.6, n_u=73, dv_grid=np.arange(3.06, 3.24, 0.01)):
    """Grid search for a return near GEO radius with low final-inclination error, with the LEO
    plane containing the Moon's position at t_flyby (Moon on the equator, so the LEO node lies
    on the Moon's direction)."""
    c = CASES[case]
    r0 = RE + c["alt"]
    rM = ephem.moon_geo(t_flyby)[0][0]
    alpha = np.arctan2(rM[1], rM[0])
    t0 = t_flyby - tof_out
    T = Transfer(t0)
    hits = []
    for raan in (alpha, alpha + np.pi):
        # u that points opposite the Moon (+/- 40 deg)
        uM = 0.0 if raan == alpha else np.pi     # Moon at the ascending (u=0) or descending (u=pi) node
        for du in np.radians(np.linspace(-40, 40, n_u)):
            u = uM + np.pi + du
            for dv in dv_grid:
                r, v = leo_state(r0, c["inc"], raan, u, dv)
                res = T.fly(t0, r, v)
                if res is None:
                    continue
                err_i = abs(res["inc"] - c["target"])
                if abs(res["rp"] - R_GEO) < 15000 and err_i < 25:
                    hits.append(dict(t0=t0, raan=raan, u=u, dv1=dv, res=res, err_i=err_i))
    return T, hits


def optimise(case, T, x0, verbose=False):
    """SLSQP on (t0 offset, raan, u, dv1): minimise dv1 + insertion with perigee radius and final
    inclination constrained."""
    c = CASES[case]
    r0 = RE + c["alt"]
    t_base = x0[0]
    cache = {}

    def run(x):
        k = tuple(np.round(x, 12))
        if k not in cache:
            r, v = leo_state(r0, c["inc"], x[1], x[2], x[3])
            cache[k] = T.fly(t_base + x[0], r, v)
        return cache[k]

    def J(x):
        res = run(x)
        return 99.0 if res is None else x[3] + insertion_dv(res, c["target"])

    def g_eq(x):
        res = run(x)
        if res is None:
            return [10.0, 10.0, 10.0]
        # final orbit in the equatorial plane: angular momentum along +z (GEO) or -z (retrograde)
        return [(res["rp"] - R_GEO) / 1000.0, res["hx"] * 10.0, res["hy"] * 10.0]

    def g_ineq(x):
        res = run(x)
        return [-1.0] if res is None else [(res["perilune_alt"] - MIN_PERILUNE_ALT) / 100.0]

    x = np.array([0.0, x0[1], x0[2], x0[3]])
    sol = minimize(J, x, method="SLSQP",
                   constraints=[dict(type="eq", fun=g_eq), dict(type="ineq", fun=g_ineq)],
                   options=dict(ftol=1e-10, maxiter=200, eps=1e-7))
    res = run(sol.x)
    return sol, res, t_base + sol.x[0]


def _kepler_reach(r0, dv1, r_target):
    """Two-body true anomaly and time (days) to reach r_target after a tangential burn at r0."""
    v = _vc(r0) + dv1
    e = r0 * v**2 / muE - 1
    if e >= 0.999:          # (near-)escape: no Kepler aim point; skip
        return None
    p = r0 * (1 + e)
    a = p / (1 - e**2)
    cosnu = (p / r_target - 1) / e
    if abs(cosnu) > 1:
        return None
    nu = np.arccos(cosnu)
    E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2))
    M = E - e * np.sin(E)
    return nu, M * np.sqrt(a**3 / muE) / DAY


def seed2(case, t_flyby, dv_grid=np.arange(3.08, 3.20, 0.004), du_deg=np.arange(-4, 4.01, 0.5),
          dt_days=np.arange(-0.4, 0.41, 0.1)):
    """Seeds aimed with two-body geometry: the LEO plane contains the Moon at t_flyby (Moon on the
    equator); the burn point and epoch are set so a Kepler orbit reaches the Moon's distance there.
    Then a small grid around that aim point."""
    c = CASES[case]
    r0 = RE + c["alt"]
    rM = ephem.moon_geo(t_flyby)[0][0]
    alpha = np.arctan2(rM[1], rM[0])
    T = Transfer(t_flyby - 5.0, span=(-3.0, 30.0))
    hits = []
    for raan, uM in ((alpha, 0.0), (alpha + np.pi, np.pi)):
        for dv in dv_grid:
            k = _kepler_reach(r0, dv, np.linalg.norm(rM))
            if k is None:
                continue
            nu, tau = k
            for dt in dt_days:
                t0 = t_flyby - tau + dt
                for du in np.radians(du_deg):
                    u = uM - nu + du
                    r, v = leo_state(r0, c["inc"], raan, u, dv)
                    res = T.fly(t0, r, v)
                    if res is None:
                        continue
                    hits.append(dict(t0=t0, raan=raan, u=u, dv1=dv, res=res,
                                     err_i=abs(res["inc"] - c["target"])))
    return T, hits


def _iso(t_days):
    from astropy import units as u
    t = (J0 + t_days * u.day).tdb
    t.precision = 6
    return t.isot


def _benchmark_check(case, dv1_ms, ins_ms):
    b = BENCHMARKS.get(case)
    if not b or case.startswith("RGEO"):
        return None
    def dist(x, ref):
        if isinstance(ref, tuple):
            return 0.0 if ref[0] <= x <= ref[1] else min(abs(x - ref[0]), abs(x - ref[1]))
        return abs(x - ref)
    d_tli, d_ins = dist(dv1_ms, b["tli"]), dist(ins_ms, b["geoim"])
    return dict(tli_diff_ms=round(d_tli, 1), insertion_diff_ms=round(d_ins, 1),
                within_50ms=bool(d_tli <= 50 and d_ins <= 50))


def run_case(case, n_crossings=2, n_starts=8, t_from=0.0, verbose=True, outdir="data/earthplane"):
    """Multi-start T2 solve for one case; writes data/earthplane/<case>.json."""
    c = CASES[case]
    retro = c["target"] > 90
    dv_grid = np.arange(3.15, 3.26, 0.006) if retro else np.arange(3.09, 3.16, 0.006)
    crossings = moon_equator_crossings(t_from, t_from + 30)[:n_crossings]
    found = []
    for tfb in crossings:
        T, hits = seed2(case, tfb, dv_grid=dv_grid, du_deg=np.arange(-3, 3.01, 1.0),
                        dt_days=np.arange(-0.3, 0.31, 0.15))
        hits = [h for h in hits if h["res"]["perilune_alt"] > 0]
        hits.sort(key=lambda h: abs(h["res"]["rp"] - R_GEO) / 1000 + h["err_i"])
        for h in hits[:n_starts]:
            sol, res, t0 = optimise(case, T, [h["t0"], h["raan"], h["u"], h["dv1"]])
            if res is None:
                continue
            ok = (sol.success and abs(res["rp"] - R_GEO) < 0.01 and abs(res["hx"]) < 1e-6 and
                  abs(res["hy"]) < 1e-6 and res["perilune_alt"] >= MIN_PERILUNE_ALT - 1e-3 and
                  ((res["inc"] > 179.9) if retro else (res["inc"] < 0.1)))
            tot = float(sol.x[3] + insertion_dv(res, c["target"]))
            if verbose:
                print(f"  {case} crossing {tfb:.2f}: ok={ok} total {tot*1000:.1f} m/s "
                      f"perilune {res['perilune_alt']:.0f} km tof {res['t_perigee']-t0:.2f} d")
            if ok:
                found.append(dict(total=tot, x=sol.x.copy(), t0=t0, res=res, T=T, tfb=tfb))
    if not found:
        raise RuntimeError(f"{case}: no feasible solution")
    best = min(found, key=lambda f: f["total"])
    res, x, t0 = best["res"], best["x"], best["t0"]
    r0 = RE + c["alt"]
    r, v = leo_state(r0, c["inc"], x[1], x[2], x[3])
    dv1 = float(x[3]) * 1000
    ins = insertion_dv(res, c["target"]) * 1000
    di = abs(c["target"] - c["inc"])
    hoh = hohmann_plane_change(r0, R_GEO, di)
    bie = bielliptic_plane_change(r0, R_GEO, di)
    direct_best = min(hoh["total"], bie["total"]) * 1000
    out = dict(
        case=case, model="Earth, Moon, Sun point masses; " + ephem.LABEL,
        leo_alt_km=c["alt"], leo_inc_deg=c["inc"], target_inc_deg=c["target"],
        tli_epoch_tdb=_iso(t0), raan_deg=float(np.degrees(x[1]) % 360), arg_lat_deg=float(np.degrees(x[2]) % 360),
        state_eme2000_km_kms=[*map(float, r), *map(float, v)],
        perilune_epoch_tdb=_iso(res["t_perilune"]), perilune_alt_km=res["perilune_alt"],
        perigee_epoch_tdb=_iso(res["t_perigee"]), perigee_radius_km=res["rp"], final_inc_deg=res["inc"],
        perigee_speed_kms=res["vp"],
        tof_days=float(res["t_perigee"] - t0),
        dv_tli_ms=dv1, dv_insertion_ms=ins, dv_total_ms=dv1 + ins,
        baselines_ms=dict(hohmann_optimal_split=hoh["total"] * 1000, hohmann_all_at_apogee=hoh["all_at_apogee"] * 1000,
                          bielliptic=bie["total"] * 1000, bielliptic_rb_km=bie["rb_km"],
                          biparabolic_limit=bie["biparabolic"] * 1000),
        saving_vs_best_direct_ms=direct_best - (dv1 + ins),
        jah_conclusion_holds=bool(dv1 + ins < direct_best),
        benchmark=BENCHMARKS.get(case), benchmark_check=_benchmark_check(case, dv1, ins),
        starts_tried=len(found), all_feasible_totals_ms=sorted(round(f["total"] * 1000, 1) for f in found),
        trust="T2",
    )
    Path(outdir).mkdir(parents=True, exist_ok=True)
    Path(outdir, f"{case}.json").write_text(json.dumps(out, indent=2))
    if verbose:
        print(f"{case}: TLI {dv1:.1f} + insertion {ins:.1f} = {dv1+ins:.1f} m/s; "
              f"best direct {direct_best:.1f}; saving {direct_best-(dv1+ins):.1f} m/s")
    return out


def state_on_millisecond(sol):
    """GMAT takes epochs to the millisecond. Coast the stored post-burn state forward (< 1 ms, same
    model) to the next whole millisecond, so GMAT starts from exactly the engine's trajectory."""
    from astropy.time import Time
    from astropy import units as u
    t = Time(sol["tli_epoch_tdb"], scale="tdb")
    t_ms = Time(t.isot[:23], scale="tdb") + 1 * u.ms if len(t.isot) > 23 else t
    t_ms = Time(t_ms.isot[:23], scale="tdb")
    d0 = (t - J0).to(u.day).value
    d1 = (t_ms - J0).to(u.day).value
    if d1 < d0:
        d1 += 0.001 / DAY
    T = Transfer(d0, span=(-1.0, 1.0))
    y0 = np.array(sol["state_eme2000_km_kms"], float)
    s = solve_ivp(_shift(T.rhs, d0), (0, (d1 - d0) * DAY), y0, method="DOP853", rtol=1e-13, atol=1e-9)
    return Time(J0 + d1 * u.day, scale="tdb").isot[:23], [float(a) for a in s.y[:, -1]]
