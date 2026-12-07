"""Phasing loops before a lunar flyby, in the full model (trust level T2).

    sarin loops 2035

A single-flyby trajectory leaves the 200 km parking orbit with one burn and reaches the Moon a day
or so later, so its launch date is fixed by where the Moon is. Phasing loops (as flown by STEREO in
2006) break that link: the spacecraft is first put into a high Earth orbit, coasts N whole
revolutions, and makes the departure burn at its last perigee. The departure from that perigee and
everything after it (flyby, Mars transfer) are left exactly as they are, so the launch can happen
any time a whole number of loops earlier.

Method (pre-declared in docs/protocols/phase1_loops.md):

* Start from a stored T2/T3 solution (perigee departure state, epoch t_N).
* Unknowns: the velocity just before the departure burn at that perigee (3 components, so the burn
  there may point anywhere) and one along-track trim at each loop's apogee.
* Propagate BACKWARD in the Sun-Earth-Moon point-mass model (JPL DE442 by default, the same
  integrator as `sarin optimize`): perigee N -> apogee N -> perigee N-1 -> ... -> perigee 0.
  Perigee 0 is the launch: its epoch must equal the chosen launch date, its radius must equal the
  200 km parking orbit, and its plane must be inclined at least 28.5 deg.
* Minimise the total: burn from the parking orbit into the first loop, plus every apogee trim,
  plus the burn at the last perigee. Compare with the single burn the stored solution needs
  (`extra_dv`). The downstream trajectory is unchanged, so its correction burn is unchanged.
* Constraints on the loops themselves: every intermediate perigee at least MIN_PERIGEE_ALT_KM, the
  loop apogees between APOGEE_MIN_KM and APOGEE_MAX_KM, and the spacecraft at least
  MIN_MOON_DIST_KM from the Moon during the loops (outside the Moon's sphere of influence, so the
  loops are not themselves lunar flybys).

Not modelled (as everywhere in the engine): finite burns, Earth oblateness, solar radiation
pressure, launch-vehicle and navigation errors. Each solve finds one local optimum.
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import numpy as np
from astropy.time import Time
from scipy.integrate import solve_ivp
from scipy.optimize import minimize

from .core import DAY, J0, RE, RM, muE, r0
from .fullmodel import Bodies, geo_rhs
from . import ephem

MIN_PERIGEE_ALT_KM = 180.0
APOGEE_MIN_KM = 120_000.0
APOGEE_MAX_KM = 450_000.0
MIN_MOON_DIST_KM = 66_000.0
INC_MIN_DEG = 28.5
INC_MAX_DEG = 29.0     # added after the Fable 5.2 code audit: an unbounded launch inclination costs
INC_MAX_ABOVE_SOURCE_DEG = 0.5   # Phase 1b: the cap is max(29.0, the source departure's own inclination + 0.5),
                                 # so a source trajectory that already leaves at 30.5 deg is not forced into a plane change
                       # Earth-rotation help that the burn total does not show
FLAG_EXTRA_MS = 60.0   # protocol: extra burns above this are investigated, not reported as results
RTOL, ATOL = 1e-11, 1e-6
# acceptance for a converged loop solution (all must hold)
TOL_PERIGEE_KM = 0.1
TOL_LAUNCH_S = 60.0
_SPLIT_KM = 60_000.0
MAX_EVALS = 900        # per solve; a solve that needs more is reported as not converged


class _Budget(Exception):
    pass   # r.v = 0 above this radius is an apogee, below it a perigee


def _days(iso: str) -> float:
    return float((Time(iso, scale="tdb") - J0).jd)


def _iso(t_days: float) -> str:
    import astropy.units as u
    return (J0 + float(t_days) * u.day).tdb.isot


def load_solution(window: str, from_file: str | None = None) -> dict:
    if from_file:
        d = json.loads(Path(from_file).read_text())
        return d.get("solution_for_gmat", d)
    from .gmat import solutions
    return solutions()[str(window)]


def vnb_burn(r, v_before, dv_v, dv_n):
    """Velocity after an impulsive burn given in the pre-burn VNB frame (GMAT: V = v/|v|, N = r x v / |r x v|)."""
    V = v_before / np.linalg.norm(v_before)
    N = np.cross(r, v_before); N /= np.linalg.norm(N)
    return v_before + dv_v * V + dv_n * N


def pre_burn_velocity(r, v_after, dv_v, dv_n, iters=50, tol=1e-15):
    """Invert vnb_burn: the velocity before a VNB burn that ends at v_after."""
    vb = np.array(v_after, float)
    for _ in range(iters):
        nxt = v_after - (vnb_burn(r, vb, dv_v, dv_n) - vb)
        if np.linalg.norm(nxt - vb) < tol:
            return nxt
        vb = nxt
    return vb


def kepler_period_days(r_peri_km: float, r_apo_km: float) -> float:
    a = 0.5 * (r_peri_km + r_apo_km)
    return 2 * np.pi * np.sqrt(a**3 / muE) / DAY


def apogee_for_period(r_peri_km: float, period_days: float) -> float:
    a = (muE * (period_days * DAY / (2 * np.pi)) ** 2) ** (1 / 3)
    return 2 * a - r_peri_km


class LoopProblem:
    """Backward shooting from the departure perigee through N phasing loops to the launch perigee."""

    def __init__(self, sol: dict, n_loops: int, t_launch_days: float, B: Bodies | None = None,
                 inc_max: float | None = None):
        self.sol = sol
        self.N = int(n_loops)
        y = np.asarray(sol["state_eme2000_km_kms"], float)
        self.rN, self.vN = y[:3], y[3:]
        self.tN = _days(sol["tli_epoch_tdb"])
        self.tL = float(t_launch_days)
        rn = np.linalg.norm(self.rN)
        self.single_burn = float(np.linalg.norm(self.vN) - np.sqrt(muE / rn))
        # local frame at the departure perigee
        self.uv = self.vN / np.linalg.norm(self.vN)
        self.ur = self.rN / rn
        self.uh = np.cross(self.ur, self.uv); self.uh /= np.linalg.norm(self.uh)
        # Kepler first guess: equal loops ending at the departure perigee
        P = (self.tN - self.tL) / self.N
        self.P0 = P
        a = (muE * (P * DAY / (2 * np.pi)) ** 2) ** (1 / 3)
        self.vph0 = float(np.sqrt(muE * (2 / rn - 1 / a)))
        self.B = B or Bodies(self.tL - 3 - 3.2 * P, self.tN + 3)   # margin: segments may integrate past the apsis
        self.rhs = geo_rhs(self.B)
        self.cache = {}
        self.nvar = 3 + 2 * self.N
        h0 = np.cross(self.rN, self.vN)
        inc_src = float(np.degrees(np.arccos(h0[2] / np.linalg.norm(h0))))
        self.inc_src = inc_src
        self.inc_max = (max(INC_MAX_DEG, round(inc_src + INC_MAX_ABOVE_SOURCE_DEG, 1)) if inc_max is None
                        else float(inc_max))   # explicit cap: the Phase 1c tilt-limit sensitivity run

    # x = [10 m/s units of speed change, tilt in-plane (mrad), tilt out-of-plane (mrad),
    #      N along-track apogee trims, N orbit-normal apogee trims (10 m/s units)]
    def _unpack(self, x):
        vph = self.vph0 + x[0] * 0.01
        d = self.uv + 1e-3 * (x[1] * self.ur + x[2] * self.uh)
        v_minus = vph * d / np.linalg.norm(d)
        t = np.asarray(x[3:], float) * 0.01
        trims = np.stack([t[:self.N], t[self.N:]], axis=1)      # (N, 2): along-track, orbit-normal
        return v_minus, trims

    def _seg(self, t_days, y, want, max_days):
        """Integrate backward from (t_days, y) to the next r.v = 0 of the wanted kind."""
        t0 = t_days * DAY
        # leave the current apsis first so the event is not found at the start
        s0 = solve_ivp(self.rhs, (t0, t0 - 0.05 * DAY), y, method="DOP853", rtol=RTOL, atol=ATOL)
        t1, y1 = s0.t[-1], s0.y[:, -1]

        def apsis(t, z):
            return z[:3] @ z[3:]
        apsis.terminal = False

        def hit(t, z):   # point-mass gravity: a perigee below the surface is allowed while solving
            return np.linalg.norm(z[:3]) - 1000.0  # (the constraints lift it); stop only near the centre
        hit.terminal = True
        s = solve_ivp(self.rhs, (t1, t0 - max_days * DAY), y1, method="DOP853", rtol=RTOL, atol=ATOL,
                      events=[apsis, hit], dense_output=True)
        t_hit = s.t_events[1][0] if len(s.t_events[1]) else -np.inf   # backward: earlier = smaller t
        for te, ye in zip(s.t_events[0], s.y_events[0]):
            if te < t_hit:          # the wanted apsis lies beyond an Earth impact
                return None
            rad = np.linalg.norm(ye[:3])
            if (want == "apo" and rad > _SPLIT_KM) or (want == "peri" and rad < _SPLIT_KM):
                return te / DAY, ye, s
        return None

    def evaluate(self, x):
        k = tuple(np.round(np.asarray(x, float), 10))
        if k in self.cache:
            return self.cache[k]
        self.n_evals = getattr(self, "n_evals", 0) + 1
        if self.n_evals > getattr(self, "max_evals", np.inf):
            raise _Budget()
        v_minus, trims = self._unpack(x)
        burnN = float(np.linalg.norm(self.vN - v_minus))
        t, y = self.tN, np.concatenate([self.rN, v_minus])
        apos, peris, moon_min = [], [], np.inf
        apo_t, peri_t = [], []
        bad = dict(J=50.0, ok=False)
        maxd = 1.6 * self.P0 + 2
        for loop in range(self.N, 0, -1):
            a = self._seg(t, y, "apo", maxd)
            if a is None:
                self.cache[k] = bad; return bad
            ta, ya, s1 = a
            moon_min = min(moon_min, self._moon_min(s1, ta, t))
            apos.append(float(np.linalg.norm(ya[:3]))); apo_t.append(float(ta))
            vh = ya[3:] / np.linalg.norm(ya[3:])
            # undo the forward-time trim. Its components are along V (velocity) and N (orbit normal) of the
            # PRE-burn state, as GMAT's VNB burn defines them; an N component turns the velocity, so the
            # pre-burn velocity is found by fixed-point iteration (found by the GMAT check, 7 Dec 2026)
            ya = ya.copy(); ya[3:] = pre_burn_velocity(ya[:3], ya[3:], trims[loop - 1, 0], trims[loop - 1, 1])
            p = self._seg(ta, ya, "peri", maxd)
            if p is None:
                self.cache[k] = bad; return bad
            tp, yp, s2 = p
            moon_min = min(moon_min, self._moon_min(s2, tp, ta))
            peris.append(float(np.linalg.norm(yp[:3]))); peri_t.append(float(tp))
            t, y = tp, yp
        rL, vL = y[:3], y[3:]
        rl = float(np.linalg.norm(rL))
        burnL = float(np.linalg.norm(vL) - np.sqrt(muE / rl))
        h = np.cross(rL, vL)
        inc = float(np.degrees(np.arccos(h[2] / np.linalg.norm(h))))
        J = burnL + float(np.sum(np.sqrt((trims ** 2).sum(axis=1) + 1e-12))) + burnN
        out = dict(J=J, ok=True, burn_launch=burnL, burn_depart=burnN, trims=trims.tolist(), t_launch=t,
                   r_launch=rl, inc=inc, apogees=apos, perigees=peris, moon_min=moon_min,
                   state_launch=np.concatenate([rL, vL]).tolist(),
                   apo_t=apo_t, peri_t=peri_t, depart_dv_vec=(self.vN - v_minus).tolist())
        self.cache[k] = out
        return out

    def _moon_min(self, s, t_end_days, t_start_days):
        tt = np.linspace(t_end_days * DAY, s.t[0], 2000)
        Y = s.sol(tt)[:3].T
        dm = np.linalg.norm(Y - self.B.m(tt / DAY), axis=1)
        return float(dm.min())

    def constraints(self):
        e = self.evaluate
        cons = [
            dict(type="eq", fun=lambda x: (e(x)["r_launch"] - r0) / 10.0 if e(x)["ok"] else 100.0),
            dict(type="eq", fun=lambda x: (e(x)["t_launch"] - self.tL) * 24.0 if e(x)["ok"] else 100.0),
            dict(type="ineq", fun=lambda x: e(x)["inc"] - INC_MIN_DEG if e(x)["ok"] else -100.0),
            dict(type="ineq", fun=lambda x: self.inc_max - e(x)["inc"] if e(x)["ok"] else -100.0),
            dict(type="ineq", fun=lambda x: (e(x)["moon_min"] - MIN_MOON_DIST_KM) / 1e4 if e(x)["ok"] else -100.0),
        ]
        for i in range(self.N - 1):        # intermediate perigees (the last one is the launch)
            cons.append(dict(type="ineq", fun=lambda x, i=i: (e(x)["perigees"][i] - RE - MIN_PERIGEE_ALT_KM) / 10.0
                             if e(x)["ok"] else -100.0))
        for i in range(self.N):
            cons.append(dict(type="ineq", fun=lambda x, i=i: (e(x)["apogees"][i] - APOGEE_MIN_KM) / 1e4 if e(x)["ok"] else -100.0))
            cons.append(dict(type="ineq", fun=lambda x, i=i: (APOGEE_MAX_KM - e(x)["apogees"][i]) / 1e4 if e(x)["ok"] else -100.0))
        return cons

    def _seed(self):
        """Fix the launch epoch first with the speed alone (1-D root), then hand over to SLSQP."""
        from scipy.optimize import brentq
        f = lambda s: (self.evaluate(np.r_[s, np.zeros(self.nvar - 1)]).get("t_launch", np.nan) - self.tL)
        grid = np.linspace(-30, 30, 25)
        vals = [f(s) for s in grid]
        for a, b, fa, fb in zip(grid[:-1], grid[1:], vals[:-1], vals[1:]):
            if np.isfinite(fa) and np.isfinite(fb) and fa * fb < 0:
                return np.r_[brentq(f, a, b, xtol=1e-6), np.zeros(self.nvar - 1)]
        return np.zeros(self.nvar)

    def solve(self, x0=None, maxiter=150):
        x0 = self._seed() if x0 is None else np.asarray(x0, float)
        self.n_evals, self.max_evals = 0, MAX_EVALS
        best = {"x": x0}

        def f(x):
            o = self.evaluate(x)
            return o["J"]
        try:
            res = minimize(f, x0, method="SLSQP", constraints=self.constraints(),
                           options=dict(maxiter=maxiter, ftol=1e-8, eps=1e-4))
        except _Budget:
            from types import SimpleNamespace
            # keep the best feasible-looking point seen so far
            pts = [(v["J"], k) for k, v in self.cache.items() if v.get("ok")]
            xb = np.array(min(pts)[1]) if pts else x0
            res = SimpleNamespace(x=xb, success=False, message=f"stopped after {MAX_EVALS} evaluations")
        self.max_evals = np.inf
        o = self.evaluate(res.x)
        feasible = bool(o["ok"]
                        and abs(o["r_launch"] - r0) <= TOL_PERIGEE_KM
                        and abs(o["t_launch"] - self.tL) * DAY <= TOL_LAUNCH_S
                        and INC_MIN_DEG - 1e-3 <= o["inc"] <= self.inc_max + 1e-3
                        and o["moon_min"] >= MIN_MOON_DIST_KM - 1
                        and all(p >= RE + MIN_PERIGEE_ALT_KM - 0.5 for p in o["perigees"][:-1])
                        and all(APOGEE_MIN_KM - 100 <= a <= APOGEE_MAX_KM + 100 for a in o["apogees"]))
        return res, o, feasible


def solve_one(sol, n_loops, t_launch_days, x0=None, B=None, inc_max=None):
    pr = LoopProblem(sol, n_loops, t_launch_days, B, inc_max=inc_max)
    res, o, feasible = pr.solve(x0)
    if not feasible:               # one restart from the end point
        res2, o2, f2 = pr.solve(res.x)
        if f2 or (o2["ok"] and o2["J"] < o["J"]):
            res, o, feasible = res2, o2, f2
    row = {
        "n_loops": n_loops, "launch_date": _iso(t_launch_days)[:10], "launch_days_after_J0": round(t_launch_days, 4),
        "feasible": feasible, "slsqp_success": bool(res.success), "slsqp_message": str(res.message),
        "x": [float(v) for v in res.x],
    }
    if o.get("ok"):
        row.update({
            "total_dv_ms": round(o["J"] * 1000, 2),
            "extra_dv_ms": round((o["J"] - pr.single_burn) * 1000, 2),
            "burn_launch_ms": round(o["burn_launch"] * 1000, 2),
            "burn_depart_ms": round(o["burn_depart"] * 1000, 2),
            "trims_ms": [[round(a * 1000, 2), round(n * 1000, 2)] for a, n in o["trims"]],   # [along, normal]
            "apogees_km": [round(a) for a in o["apogees"]],
            "perigee_alts_km": [round(p - RE, 2) for p in o["perigees"]],
            "launch_epoch_tdb": _iso(o["t_launch"]),
            "inclination_deg": round(o["inc"], 3),
            "inclination_cap_deg": pr.inc_max,
            "moon_min_km": round(o["moon_min"]),
            "launch_state_eme2000_km_kms": o["state_launch"],
            # for the GMAT check, in forward-time order (first loop first)
            "apogee_epochs_tdb": [_iso(t) for t in o["apo_t"][::-1]],
            "perigee_epochs_tdb": [_iso(t) for t in o["peri_t"][::-1]],
            "trims_forward_kms": [[float(a), float(n)] for a, n in o["trims"]],   # VNB [V, N] per apogee
            "depart_dv_eme2000_kms": o["depart_dv_vec"],
        })
    return row, pr


def plan_dates(sol, counts=(1, 2, 3), step_days=1.0, min_lead_days=0.0):
    """Launch dates to try, each with the fewest loops whose apogee fits the declared range."""
    y = np.asarray(sol["state_eme2000_km_kms"], float)
    rp = float(np.linalg.norm(y[:3]))
    Pmin, Pmax = kepler_period_days(rp, APOGEE_MIN_KM), kepler_period_days(rp, APOGEE_MAX_KM)
    tN = _days(sol["tli_epoch_tdb"])
    out = []
    lead = max(step_days, min_lead_days)
    while lead <= max(counts) * Pmax + 1e-9:
        n = next((n for n in sorted(counts) if Pmin <= lead / n <= Pmax), None)
        if n is not None:
            out.append((n, tN - lead))
        lead += step_days
    return out, (Pmin, Pmax)


def run(window, outdir="runs", counts=(1, 2, 3), step_days=1.0, from_file=None, progress=print,
        min_lead_days=0.0, tag=""):
    from .provenance import write_manifest
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    sol = load_solution(window, from_file)
    tN = _days(sol["tli_epoch_tdb"])
    plan, (Pmin, Pmax) = plan_dates(sol, counts, step_days, min_lead_days)
    B = Bodies(tN - (max(counts) + 2) * Pmax - 5, tN + 3)
    rows, warm = [], {}
    t_start = time.time()
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        for n, tl in plan:
            t0 = time.time()
            row, pr = solve_one(sol, n, tl, warm.get(n), B)
            if row["feasible"]:
                warm[n] = row["x"]
            rows.append(row)
            progress(f"  {row['launch_date']}  {n} loop(s): "
                     + (f"extra {row['extra_dv_ms']:+.1f} m/s, apogee(s) {row['apogees_km']} km, "
                        f"{'OK' if row['feasible'] else 'NOT feasible'}" if 'extra_dv_ms' in row else "no solution")
                     + f"  ({time.time()-t0:.0f} s)")
    single = float(np.linalg.norm(np.asarray(sol['state_eme2000_km_kms'])[3:]) - np.sqrt(muE / np.linalg.norm(np.asarray(sol['state_eme2000_km_kms'])[:3])))
    for r in rows:
        r["flag_investigate"] = bool(r.get("extra_dv_ms") is not None and r["extra_dv_ms"] > FLAG_EXTRA_MS)
    ok = [r for r in rows if r["feasible"] and not r["flag_investigate"]]
    le50 = sorted(r["launch_date"] for r in ok if r["extra_dv_ms"] <= 50.0)
    res = {
        "window": str(window),
        "trust_level": "T2" if ok else "none",
        "model": f"Sun, Earth, Moon point masses near Earth; {ephem.LABEL}; impulsive burns",
        "source_solution": {"departure_epoch_tdb": sol["tli_epoch_tdb"], "flyby_epoch_tdb": sol.get("flyby_epoch_tdb"),
                            "single_burn_ms": round(single * 1000, 2), "from_file": from_file or "stored Sarin window solution"},
        "declared_limits": {"min_perigee_alt_km": MIN_PERIGEE_ALT_KM, "apogee_km": [APOGEE_MIN_KM, APOGEE_MAX_KM],
                            "min_moon_dist_km": MIN_MOON_DIST_KM, "min_inclination_deg": INC_MIN_DEG,
                            "max_inclination_deg": f"max({INC_MAX_DEG}, source inclination + {INC_MAX_ABOVE_SOURCE_DEG})",
                            "flag_extra_above_ms": FLAG_EXTRA_MS,
                            "loop_period_days": [round(Pmin, 3), round(Pmax, 3)]},
        "rows": rows,
        "summary": {
            "dates_tried": len(rows), "dates_feasible": len(ok),
            "baseline": "extra burn is measured from the stored single-flyby T2 departure burn; compare with "
                        "Phase 0 own_minimum_plus_50.moon (days within 50 m/s of the flyby's own minimum)",
            "headline_launch_days_within_50ms": len(le50) + 1,   # + the stored departure date itself (extra 0)
            "headline_note": f"1-day launch-date steps; the stored single-flyby date counts as one day",
            "dates_flagged_above_60ms": [r["launch_date"] for r in rows if r["flag_investigate"]],
            "dates_not_converged": [r["launch_date"] for r in rows if not r["feasible"]],
            "earliest_feasible_launch": min((r["launch_date"] for r in ok), default=None),
            "max_extra_dv_ms": max((r["extra_dv_ms"] for r in ok), default=None),
            "median_extra_dv_ms": float(np.median([r["extra_dv_ms"] for r in ok])) if ok else None,
        },
        "runtime_s": round(time.time() - t_start),
    }
    f = out / f"loops_{window}{tag}.json"
    f.write_text(json.dumps(res, indent=2))
    write_manifest(out / f"loops_{window}{tag}.manifest.json", command="loops",
                   args={"window": str(window), "counts": list(counts), "step_days": step_days, "from": from_file,
                         "min_lead_days": min_lead_days}, outputs=[f])
    return res


def summarise(r):
    s = r["summary"]; src = r["source_solution"]
    lines = [f"Mars window {r['window']}: phasing loops before the lunar flyby (trust level {r['trust_level']})",
             f"  Departure from perigee {src['departure_epoch_tdb'][:10]} (single burn {src['single_burn_ms']:.1f} m/s), flyby {str(src['flyby_epoch_tdb'])[:10]}",
             f"  Launch dates tried {s['dates_tried']}, feasible {s['dates_feasible']}; earliest feasible {s['earliest_feasible_launch']}",
             f"  Extra burn for the loops: median {s['median_extra_dv_ms']} m/s, worst {s['max_extra_dv_ms']} m/s",
             f"  Launch days with extra burn <= 50 m/s: {s['headline_launch_days_within_50ms']} (single flyby alone: 1)",
             f"  Flagged (> 60 m/s): {s['dates_flagged_above_60ms'] or 'none'}; not converged: {s['dates_not_converged'] or 'none'}"]
    return "\n".join(lines)
