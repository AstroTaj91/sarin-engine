"""Mission 1: Moon flyby departures to newly discovered near-Earth asteroids.

Fast survey (trust level T1, patched conics):
  * asteroid states from osculating elements (JPL SBDB), two-body propagation
  * Earth and Moon from JPL DE442 (SPICE kernel; DE421 in legacy mode)
  * direct launch: single burn from a 200 km circular orbit, zero-revolution Lambert arc
  * Moon route: same burn, one unpowered lunar flyby (periapsis >= 100 km), then the Lambert arc,
    using the same geocentric model as the Sarin window survey (search421)

Two mission types per asteroid:
  * flyby:      cost = departure burn, arrival speed capped at VINF_FLYBY_MAX
  * rendezvous: cost = departure burn + speed change to match the asteroid
"""
from __future__ import annotations

import json
import numpy as np

from .core import DAY, EPS, J0, dv_leo, lambert, muE, muS, r0, vc, RM, muM, date
from .ephem import Ephem, moon_geo
from .lunar import vel_for_asym, tof_from_perigee

E = Ephem()
AU = 149597870.7
RPF = RM + 100.0
VINF_FLYBY_MAX = 15.0  # km/s
TOF = np.arange(20, 721, 10.0)
C3L = np.concatenate([np.arange(-1.9, 0, 0.2), np.arange(0.05, 6.0, 0.25), np.arange(6.5, 30.5, 1.0), np.arange(32, 62, 2.0)])
PSI = np.radians(np.arange(0, 360, 6.0))
_cE, _sE = np.cos(EPS), np.sin(EPS)


def c3_from_dv(dv):
    return (dv + vc) ** 2 - 2 * muE / r0


class Asteroid:
    """Two-body heliocentric state from SBDB osculating elements (ecliptic J2000), returned in the
    ICRF/J2000 equatorial frame. t is days since core.J0 (TDB)."""

    def __init__(self, row: dict):
        self.name = row["pdes"]
        self.a = float(row["a"]) * AU
        self.e = float(row["e"])
        self.i, self.om, self.w, self.ma = (np.radians(float(row[k])) for k in ("i", "om", "w", "ma"))
        self.t0 = float(row["epoch"]) - J0.jd
        self.n = np.sqrt(muS / self.a**3)
        ci, si, co, so, cw, sw = np.cos(self.i), np.sin(self.i), np.cos(self.om), np.sin(self.om), np.cos(self.w), np.sin(self.w)
        P = np.array([co * cw - so * sw * ci, so * cw + co * sw * ci, sw * si])
        Q = np.array([-co * sw - so * cw * ci, -so * sw + co * cw * ci, cw * si])
        R = np.array([[1, 0, 0], [0, _cE, -_sE], [0, _sE, _cE]])
        self.P, self.Q = R @ P, R @ Q

    def state(self, t):
        t = np.asarray(t, float)
        M = self.ma + self.n * (t - self.t0) * DAY
        Ek = M.copy()
        for _ in range(30):
            Ek = Ek - (Ek - self.e * np.sin(Ek) - M) / (1 - self.e * np.cos(Ek))
        cE, sE = np.cos(Ek), np.sin(Ek)
        b = np.sqrt(1 - self.e**2)
        x, y = self.a * (cE - self.e), self.a * b * sE
        rdot = self.n * self.a / (1 - self.e * cE)
        vx, vy = -rdot * sE, rdot * b * cE
        pos = x[..., None] * self.P + y[..., None] * self.Q
        vel = vx[..., None] * self.P + vy[..., None] * self.Q
        return pos, vel


def direct(ast: Asteroid, t0: float, t1: float, step: float = 2.0):
    """Best direct launches over [t0, t1). Returns grids for flyby and rendezvous costs (km/s)."""
    D = np.arange(t0, t1, step)
    DD, TT = np.meshgrid(D, TOF, indexing="ij")
    pe, ve = E.earth(DD)
    pa, va = ast.state(DD + TT)
    V1, V2 = lambert(pe, pa, TT * DAY)
    C3 = ((V1 - ve) ** 2).sum(-1)
    arr = np.linalg.norm(V2 - va, axis=-1)
    dep = dv_leo(C3)
    ok = np.isfinite(dep) & np.isfinite(arr)
    fly = np.where(ok & (arr <= VINF_FLYBY_MAX), dep, np.inf)
    ren = np.where(ok, dep + arr, np.inf)
    return D, fly, ren, C3, arr


def lunar(ast: Asteroid, tc: float, half: float = 30.0, step: float = 0.5):
    """Best Moon-flyby departures with lunar periapsis in [tc-half, tc+half]."""
    TF = np.arange(tc - half, tc + half, step)
    rM, vM = moon_geo(TF)
    vp = np.sqrt(C3L + 2 * muE / r0)
    depL = dv_leo(C3L)
    best_fly = np.full(len(TF), np.inf)
    best_ren = np.full(len(TF), np.inf)
    det_fly, det_ren = {}, {}
    for it, tf in enumerate(TF):
        r = rM[it]; vm = vM[it]; rn = np.linalg.norm(r); rh = r / rn
        te = tf + 3.0
        pe, ve = E.earth(np.full(len(TOF), te))
        pa, va = ast.state(te + TOF)
        V1, V2 = lambert(pe, pa, TOF * DAY)
        Vreq = V1 - ve
        arr = np.linalg.norm(V2 - va, axis=1)
        good = np.isfinite(Vreq).all(1) & np.isfinite(arr)
        Vreq = np.where(good[:, None], Vreq, 1.0)
        vel, val, _ = vel_for_asym(r, Vreq)
        val &= good[:, None]
        w = vel - vm
        vtot = np.sqrt(C3L + 2 * muE / rn); vt = r0 * vp / rn
        vr = np.sqrt(np.maximum(vtot**2 - vt**2, 0)); reach = vtot >= vt
        e1 = np.cross(rh, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(rh, e1)
        td = np.cos(PSI)[:, None] * e1 + np.sin(PSI)[:, None] * e2
        vin = vr[:, None, None] * rh + vt[:, None, None] * td[None]
        win = vin - vm
        vi = np.linalg.norm(win, axis=-1)
        wf = w.reshape(-1, 3); vo = np.linalg.norm(wf, axis=-1)
        okm = val.reshape(-1)
        cosa = np.einsum("kpj,mj->kpm", win, wf) / (vi[..., None] * vo[None, None, :] + 1e-12)
        al = np.arccos(np.clip(cosa, -1, 1))
        ein = 1 + RPF * vi**2 / muM; eout = 1 + RPF * vo**2 / muM
        dcap = np.arcsin(1 / ein)[..., None] + np.arcsin(1 / eout)[None, None, :]
        dvp = np.abs(np.sqrt(vo**2 + 2 * muM / RPF)[None, None, :] - np.sqrt(vi**2 + 2 * muM / RPF)[..., None])
        extra = np.where(al > dcap, 2 * vo[None, None, :] * np.sin((al - dcap) / 2), 0)
        cf = np.where(okm[None, None, :] & reach[:, None, None], dvp + extra, np.inf)
        tot = depL[:, None, None] + cf                         # departure burn + any flyby correction
        dep_m = tot.reshape(-1, tot.shape[-1]).min(0)          # best per Lambert branch (M = 4*TOF)
        arr_m = np.repeat(arr, 4); tof_m = np.repeat(TOF, 4)
        fly_m = np.where(arr_m <= VINF_FLYBY_MAX, dep_m, np.inf)
        ren_m = dep_m + arr_m
        jf, jr = int(np.argmin(fly_m)), int(np.argmin(ren_m))
        best_fly[it], best_ren[it] = fly_m[jf], ren_m[jr]
        det_fly[it] = dict(tof=float(tof_m[jf]), arr=float(arr_m[jf]), c3_out=float((Vreq[jf // 4] ** 2).sum()))
        det_ren[it] = dict(tof=float(tof_m[jr]), arr=float(arr_m[jr]), c3_out=float((Vreq[jr // 4] ** 2).sum()))
    return TF, best_fly, best_ren, det_fly, det_ren


def survey(row: dict, t0: float, t1: float, do_lunar: bool = True) -> dict:
    ast = Asteroid(row)
    D, fly, ren, C3, arr = direct(ast, t0, t1)
    out = {"name": ast.name, "H": row.get("H"), "occ": row.get("condition_code"), "first_obs": row.get("first_obs")}
    for kind, g in (("flyby", fly), ("rendezvous", ren)):
        i, j = np.unravel_index(np.argmin(g), g.shape)
        out[kind] = {"direct_dv": float(g[i, j]), "direct_c3": float(C3[i, j]), "launch": date(float(D[i])),
                     "tof": float(TOF[j]), "arr": float(arr[i, j]), "t_launch": float(D[i])}
    if do_lunar:
        for kind in ("flyby", "rendezvous"):
            d = out[kind]
            if not np.isfinite(d["direct_dv"]):
                continue
            TF, bf, br, df, dr = lunar(ast, d["t_launch"])
            b = bf if kind == "flyby" else br
            det = df if kind == "flyby" else dr
            k = int(np.argmin(b))
            if np.isfinite(b[k]):
                dep = b[k] - (0 if kind == "flyby" else det[k]["arr"])
                d["moon"] = {"dv": float(b[k]), "flyby_date": date(float(TF[k])), "tof": det[k]["tof"],
                             "arr": det[k]["arr"], "dep_dv": float(dep), "c3_equiv": float(c3_from_dv(dep))}
                d["saving_ms"] = (d["direct_dv"] - float(b[k])) * 1000
    return out


def load_sbdb(path: str) -> list[dict]:
    d = json.load(open(path))
    return [dict(zip(d["fields"], r)) for r in d["data"]]


# ---------------------------------------------------------------------------------------------
# Rideshare question: a small satellite released on a host's trans-lunar trajectory.
# The host sets the launch date and the energy (C3 about -1.9 km^2/s^2, just enough to reach the
# Moon). The small satellite pays only for steering its lunar flyby: the "cf" term below, which
# is the speed change it needs at the Moon (zero when an unpowered flyby already gives the right
# exit direction and speed). Assumes the satellite can choose where it passes the Moon (a small
# correction a few days earlier), and a single flyby (no extra Earth or lunar loops).
C3_HOST = -1.9


def flyby_time(tli: np.ndarray, c3: float = C3_HOST):
    """Lunar flyby epoch for a trans-lunar injection at each date (two fixed-point passes)."""
    tf = tli + 4.5
    for _ in range(2):
        r, _ = moon_geo(tf)
        tof = tof_from_perigee(np.full(len(tli), c3), np.linalg.norm(r, axis=1))
        tf = tli + tof / DAY
    return tf


def rideshare(ast, tli: np.ndarray, c3: float = C3_HOST, vinf_max: float = VINF_FLYBY_MAX, return_typical: bool = False):
    """For each trans-lunar injection date: the small satellite's own speed change (km/s) at the
    lunar flyby to set up a flyby of the asteroid, plus details of the best option."""
    TF = flyby_time(tli, c3)
    rM, vM = moon_geo(TF)
    vp = np.sqrt(c3 + 2 * muE / r0)
    best = np.full(len(tli), np.inf)
    typ = np.full(len(tli), np.inf)  # median over host approach directions: a typical, unchosen host
    det = [None] * len(tli)
    for it, tf in enumerate(TF):
        r = rM[it]; vm = vM[it]; rn = np.linalg.norm(r); rh = r / rn
        te = tf + 3.0
        pe, ve = E.earth(np.full(len(TOF), te))
        pa, va = ast.state(te + TOF)
        V1, V2 = lambert(pe, pa, TOF * DAY)
        Vreq = V1 - ve
        arr = np.linalg.norm(V2 - va, axis=1)
        good = np.isfinite(Vreq).all(1) & np.isfinite(arr) & (arr <= vinf_max)
        if not good.any():
            continue
        Vreq = np.where(good[:, None], Vreq, 1.0)
        vel, val, _ = vel_for_asym(r, Vreq)
        val &= good[:, None]
        w = (vel - vm).reshape(-1, 3); vo = np.linalg.norm(w, axis=-1)
        vtot = np.sqrt(c3 + 2 * muE / rn); vt = r0 * vp / rn
        if vtot < vt:
            continue
        vr = np.sqrt(vtot**2 - vt**2)
        e1 = np.cross(rh, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(rh, e1)
        td = np.cos(PSI)[:, None] * e1 + np.sin(PSI)[:, None] * e2
        win = vr * rh + vt * td - vm
        vi = np.linalg.norm(win, axis=-1)
        cosa = (win @ w.T) / (vi[:, None] * vo[None, :] + 1e-12)
        al = np.arccos(np.clip(cosa, -1, 1))
        dcap = np.arcsin(1 / (1 + RPF * vi**2 / muM))[:, None] + np.arcsin(1 / (1 + RPF * vo**2 / muM))[None, :]
        dvp = np.abs(np.sqrt(vo**2 + 2 * muM / RPF)[None, :] - np.sqrt(vi**2 + 2 * muM / RPF)[:, None])
        extra = np.where(al > dcap, 2 * vo[None, :] * np.sin((al - dcap) / 2), 0)
        cf = np.where(val.reshape(-1)[None, :], dvp + extra, np.inf)
        p, m = np.unravel_index(np.argmin(cf), cf.shape)
        best[it] = cf[p, m]
        typ[it] = np.median(cf.min(1))
        if np.isfinite(best[it]):
            det[it] = dict(flyby=float(tf), tof=float(TOF[m // 4]), arr=float(arr[m // 4]),
                           vinf_out=float(np.linalg.norm(Vreq[m // 4])))
    if return_typical:
        return TF, best, det, typ
    return TF, best, det


# ---------------------------------------------------------------------------------------------
# Trust level T2: the same asteroid, but its path is integrated with the pull of the Sun, Earth,
# Moon, Venus, Mars, Jupiter and Saturn (JPL DE442 positions via SPICE). This matters most for the targets
# we care about, because they are reachable precisely when they pass close to Earth.
_GM = {"earth": 398600.435, "moon": 4902.800, "venus": 324858.592, "mars": 42828.375,
       "jupiter": 126712764.8, "saturn": 37940585.2}


def _helio(name, t):
    from . import ephem as e4
    if name == "earth":
        return e4.earth_helio(t)[0][0]
    if name == "moon":
        pe = e4.earth_helio(t)[0][0]
        return pe + e4.moon_geo(t)[0][0]
    p, _ = e4._pv(name if name != "mars" else "mars", t)
    return p[0] - e4.sun_bary(t)[0][0]


class NBodyAsteroid:
    """Heliocentric path from SBDB osculating elements, integrated with planetary perturbations.
    Same interface as Asteroid: state(t) with t in days since core.J0."""

    def __init__(self, row: dict, t_end: float, t_start: float = -800.0, rtol: float = 1e-11):
        from scipy.integrate import solve_ivp
        two = Asteroid(row)
        self.name = two.name
        t0 = two.t0
        p0, v0 = two.state(np.array([t0]))
        y0 = np.concatenate([p0[0], v0[0]])

        def f(t, y):
            r = y[:3]
            a = -muS * r / np.linalg.norm(r) ** 3
            for k, gm in _GM.items():
                rk = _helio(k, t)
                d = rk - r
                a += gm * (d / np.linalg.norm(d) ** 3 - rk / np.linalg.norm(rk) ** 3)
            return np.concatenate([y[3:] * DAY, a * DAY])  # time in days

        spans = []
        for tb in ([t_end] if t_end > t0 else []) + ([t_start] if t_start < t0 else []):
            spans.append(solve_ivp(f, (t0, tb), y0, method="DOP853", rtol=rtol, atol=1e-3, dense_output=True))
        self.sols = spans
        self.t0 = t0

    def state(self, t):
        t = np.asarray(t, float)
        flat = t.ravel()
        out = np.empty((flat.size, 6))
        for s in self.sols:
            lo, hi = sorted(s.t[[0, -1]])
            m = (flat >= lo) & (flat <= hi)
            if m.any():
                out[m] = s.sol(flat[m]).T
        return out[:, :3].reshape(t.shape + (3,)), out[:, 3:].reshape(t.shape + (3,))
