"""Planar circular restricted three-body problem (Earth-Moon), used only as a method check.

Reproduces the published optimum of He, Ma & Li (2021), "Properties of the lunar gravity assisted
transfers from LEO to the retrograde-GEO", Scientific Reports 11, 19300
(doi:10.1038/s41598-021-98231-1): a two-impulse transfer from a 6545 km (167 km altitude)
prograde circular LEO, through one lunar swing-by, to a retrograde circular orbit at GEO radius
(42164 km). Published optimum: total 4.2509 km/s at a transfer time of 1.76 TU (7.65 days), with
perilune altitude 552.6 to 621.9 km (the range comes from their Sun-perturbed runs).

Their Table 1 (Earth-Moon constants) is not reproduced in the text we could read, so the
constants below are the common ones; the result is reported against both their total and their
transfer time, and the constants are listed in the output so anyone can swap them.

Units: lengths in L (Earth-Moon distance), times in TU = 1/n, velocities in L/TU.
Delta-v is measured relative to the Earth in an inertial (non-rotating) frame.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar, fsolve

MU_E = 398600.44            # km^3/s^2, as printed in He, Ma & Li (2021)
MU = 0.012150585609624       # Earth-Moon mass ratio M_moon/(M_earth+M_moon) (common value)
L_KM = 384400.0              # km
R_MOON = 1737.4              # km
GM_SYS = MU_E / (1 - MU)
N = np.sqrt(GM_SYS / L_KM**3)   # rad/s
TU_S = 1 / N
VU = L_KM / TU_S             # km/s per L/TU
R0_KM = 6545.0               # 6378 + 167
RF_KM = 42164.0              # 6378 + 35786

E = np.array([-MU, 0.0])
M = np.array([1 - MU, 0.0])


def rhs(t, y):
    x, yy, vx, vy = y
    r1 = np.hypot(x + MU, yy)
    r2 = np.hypot(x - 1 + MU, yy)
    ax = 2 * vy + x - (1 - MU) * (x + MU) / r1**3 - MU * (x - 1 + MU) / r2**3
    ay = -2 * vx + yy - (1 - MU) * yy / r1**3 - MU * yy / r2**3
    return [vx, vy, ax, ay]


def earth_rel_inertial(y):
    """Position and inertial velocity relative to the Earth (dimensionless)."""
    r = y[:2] - E
    v = y[2:] + np.array([-y[1], y[0] + MU])  # + omega x (r_bary - r_E) where omega x r_E = (0,-MU)... see below
    # omega = +z; omega x (x, y) = (-y, x); applied to (r_bary - r_E) = (x+MU, y): (-y, x+MU)
    return r, v


def depart(theta, dv1_kms):
    """State just after a prograde tangential burn of dv1 on the circular LEO, at angle theta
    (rotating frame, measured from the Earth-Moon line)."""
    r0 = R0_KM / L_KM
    vc = np.sqrt(MU_E / R0_KM) / VU
    u = np.array([np.cos(theta), np.sin(theta)])
    t = np.array([-np.sin(theta), np.cos(theta)])          # prograde (counter-clockwise)
    pos = E + r0 * u
    v_in = (vc + dv1_kms / VU) * t                          # inertial, Earth-relative
    v_rot = v_in - np.array([-(pos[1]), pos[0] + MU])       # subtract omega x (pos - E)
    return np.concatenate([pos, v_rot])


def _perigee_event(t, y):
    r = y[:2] - E
    rel_v = y[2:] + np.array([-y[1], y[0] + MU])
    return r @ rel_v


def fly(theta, dv1_kms, t_max=12.0 / (TU_S / 86400), min_t=2.0 / (TU_S / 86400)):
    """Propagate to the first Earth perigee after min_t (well after the lunar pass).
    Returns dict with perigee radius (km), time (TU), inertial perigee speed (km/s), sense
    (+1 prograde, -1 retrograde) and minimum perilune altitude (km)."""
    y0 = depart(theta, dv1_kms)

    def ev(t, y):
        return _perigee_event(t, y) if t > min_t else 1.0
    ev.direction = 1.0          # r.v crosses from - to +: a perigee
    ev.terminal = True

    def hit_moon(t, y):
        return np.hypot(y[0] - 1 + MU, y[1]) - R_MOON / L_KM
    hit_moon.terminal = True

    s = solve_ivp(rhs, (0, t_max), y0, method="DOP853", rtol=1e-12, atol=1e-13,
                  events=[ev, hit_moon], dense_output=True)
    if s.t_events[1].size:
        return None
    if not s.t_events[0].size:
        return None
    tp = s.t_events[0][0]
    yp = s.sol(tp)
    r, v = earth_rel_inertial(yp)
    tt = np.linspace(0, tp, 20000)
    Y = s.sol(tt)
    dm = np.hypot(Y[0] - 1 + MU, Y[1]) * L_KM
    h = r[0] * v[1] - r[1] * v[0]
    return dict(rp_km=float(np.linalg.norm(r) * L_KM), t_tu=float(tp),
                vp_kms=float(np.linalg.norm(v) * VU), sense=int(np.sign(h)),
                perilune_alt_km=float(dm.min() - R_MOON))


def total_dv(dv1, res):
    """dv1 + insertion into the circular orbit at the perigee (same sense as the arrival)."""
    return dv1 + (res["vp_kms"] - np.sqrt(MU_E / RF_KM))


def solve_for_time(T_tu, guess):
    """Find (theta, dv1) such that the perigee comes at time T_tu with radius RF_KM."""
    def g(x):
        th, dv = x
        r = fly(th, dv, t_max=T_tu * 1.6)
        if r is None:
            return [1e3, 1e3]
        return [(r["rp_km"] - RF_KM) / 1000.0, (r["t_tu"] - T_tu) * 10]
    x, info, ier, msg = fsolve(g, guess, full_output=True, xtol=1e-12)
    r = fly(*x, t_max=T_tu * 1.6)
    ok = ier == 1 and r is not None and abs(r["rp_km"] - RF_KM) < 0.01 and abs(r["t_tu"] - T_tu) < 1e-7
    return x, r, ok


def scan(dv1_grid=np.arange(3.200, 3.2251, 0.005), theta_grid=np.radians(np.arange(222.0, 226.0, 0.05))):
    """Coarse scan for retrograde returns with perigee near GEO radius."""
    hits = []
    for dv in dv1_grid:
        for th in theta_grid:
            r = fly(th, dv)
            if r and r["sense"] < 0 and abs(r["rp_km"] - RF_KM) < 3000:
                hits.append((th, dv, r))
    return hits


def reproduce(verbose=True):
    """Method check: find the minimum-total transfer over transfer time and compare with the paper."""
    hits = scan()
    if not hits:
        raise RuntimeError("no retrograde returns found in the scan")
    # Seed: the hit closest to GEO radius
    th0, dv0, r0 = min(hits, key=lambda h: abs(h[2]["rp_km"] - RF_KM))
    # bring it onto the rp = RF family at its own time
    x, r, ok = solve_for_time(r0["t_tu"], [th0, dv0])
    family = {}

    def J(T):
        nonlocal x
        xx, rr, okk = solve_for_time(T, x)
        if not okk or rr["sense"] > 0:
            return 99.0
        x = xx
        family[round(T, 6)] = (float(xx[0]), float(xx[1]), rr)
        return total_dv(xx[1], rr)

    # walk the family over transfer time and pick the minimum
    Ts = np.arange(round(r["t_tu"], 2), 1.30, -0.02)
    Ts = np.concatenate([Ts, np.arange(round(r["t_tu"], 2) + 0.02, 2.6, 0.02)])
    vals = []
    x_start = x.copy()
    for T in sorted(Ts[Ts < r["t_tu"] + 1e-9], reverse=True):
        vals.append((T, J(T)))
    x = x_start.copy()
    for T in sorted(Ts[Ts > r["t_tu"] + 1e-9]):
        vals.append((T, J(T)))
    vals = sorted(v for v in vals if v[1] < 90)
    Tb = min(vals, key=lambda v: v[1])[0]
    x = np.array(family[round(Tb, 6)][:2])
    opt = minimize_scalar(J, bracket=(Tb - 0.02, Tb, Tb + 0.02), tol=1e-8)
    Topt = opt.x
    th, dv1, rr = family[min(family, key=lambda k: abs(k - Topt))]
    out = dict(
        constants=dict(mu=MU, L_km=L_KM, mu_E=MU_E, TU_days=TU_S / 86400, R0_km=R0_KM, RF_km=RF_KM,
                       R_moon_km=R_MOON),
        optimum=dict(t_tu=float(Topt), t_days=float(Topt * TU_S / 86400), theta_deg=float(np.degrees(th) % 360),
                     dv1_kms=dv1, dv2_kms=float(rr["vp_kms"] - np.sqrt(MU_E / RF_KM)),
                     total_kms=float(opt.fun), perilune_alt_km=rr["perilune_alt_km"]),
        published=dict(total_kms=4.2509, t_tu=1.76, t_days=7.65, perilune_alt_km=[552.61, 621.90]),
        family=[dict(t_tu=T, total_kms=v) for T, v in vals],
    )
    if verbose:
        o = out["optimum"]
        print(f"CR3BP optimum: total {o['total_kms']:.4f} km/s at {o['t_tu']:.3f} TU ({o['t_days']:.2f} d); "
              f"dv1 {o['dv1_kms']:.4f}, dv2 {o['dv2_kms']:.4f}; perilune {o['perilune_alt_km']:.1f} km")
        print("Published: 4.2509 km/s at 1.76 TU (7.65 d); perilune 552.6-621.9 km")
    return out
