"""Full-gravity re-optimisation of lunar-rideshare paths to new asteroids (trust level T2+, then T3 in GMAT).

The survey (neo.rideshare) uses patched conics, which turned out to underestimate the small satellite's
own push by tens to hundreds of m/s once flown in GMAT. Here each path is re-solved with full gravity:

- the host releases the satellite on its trans-lunar path (state from neo_t3.build, C3 about -1.9);
- one day later the satellite makes one burn (3 components), which re-aims its lunar flyby;
- the path is integrated heliocentrically with the Sun, Earth, Moon, Venus, Mars, Jupiter and Saturn
  (JPL DE442 via SPICE) to the encounter date T, where it must reach the asteroid (n-body asteroid path);
- for each launch day near the survey's choice, the burn is solved by damped Newton iteration, and T is
  scanned to find the smallest burn.
The best solution is then handed to GMAT (neo_t3.write_script) as the starting guess, so GMAT checks it
independently with its own propagator and corrector.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline

from . import ephem, neo, neo_t3
from .core import DAY, J0, RM, muE, muM, muS
from .search421 import tday

GM = {"earth": muE, "moon": muM, "venus": 324858.592, "mars": 42828.375,
      "jupiter": 126712764.8, "saturn": 37940585.2}


class Field:
    """Heliocentric positions of the perturbing bodies as splines over [t0, t1] (days since J0)."""

    def __init__(self, t0, t1):
        tf = np.arange(t0 - 1, t1 + 1, 1 / 48)
        tc = np.arange(t0 - 1, t1 + 1, 0.5)
        ps_f = ephem.sun_bary(tf)[0]
        pe = ephem.earth_helio(tf)[0]
        self.sp = {"earth": CubicSpline(tf, pe), "moon": CubicSpline(tf, pe + ephem.moon_geo(tf)[0])}
        ps_c = ephem.sun_bary(tc)[0]
        for k in ("venus", "mars", "jupiter", "saturn"):
            self.sp[k] = CubicSpline(tc, ephem._pv(k, tc)[0] - ps_c)

    def rhs(self, t, y):
        td = t / DAY
        r = y[:3]
        a = -muS * r / np.linalg.norm(r) ** 3
        for k, gm in GM.items():
            rk = self.sp[k](td)
            d = rk - r
            a += gm * (d / np.linalg.norm(d) ** 3 - rk / np.linalg.norm(rk) ** 3)
        return np.concatenate([y[3:], a])


def helio_start(sol):
    """Heliocentric state at the host's TLI from the geocentric GMAT start state."""
    t = sol["tli_epoch_jd_tdb"] - J0.jd
    pe, ve = ephem.earth_helio(np.array([t]))
    y = np.array(sol["state_eme2000_km_kms"])
    return t, np.concatenate([y[:3] + pe[0], y[3:] + ve[0]])


class Shot:
    def __init__(self, sol, ast, field):
        self.t0, y0 = helio_start(sol)
        self.f = field
        self.ast = ast
        s = solve_ivp(field.rhs, (self.t0 * DAY, (self.t0 + 1) * DAY), y0, method="DOP853", rtol=1e-12, atol=1e-6)
        self.y1 = s.y[:, -1]
        self.t1 = self.t0 + 1.0
        self.calls = 0

    def fly(self, dv, T):
        """Position at T after a burn dv (km/s) at release + 1 day; also the closest lunar distance."""
        self.calls += 1
        y = self.y1.copy(); y[3:] += dv

        def moon_hit(t, yy):
            return np.linalg.norm(yy[:3] - self.f.sp["moon"](t / DAY)) - (RM + 50.0)
        moon_hit.terminal = True
        s = solve_ivp(self.f.rhs, (self.t1 * DAY, T * DAY), y, method="DOP853", rtol=1e-11, atol=1e-4,
                      events=moon_hit)
        if s.status == 1:
            return None
        return s.y[:3, -1]

    def miss(self, dv, T):
        p = self.fly(dv, T)
        if p is None:
            return None
        pa, _ = self.ast.state(np.array([T]))
        return p - pa[0]

    def solve(self, T, dv0, iters=25, tol_km=50.0, h=2e-5, max_step=0.02):
        """Damped Newton for the burn that reaches the asteroid at T."""
        dv = np.array(dv0, float)
        F = self.miss(dv, T)
        if F is None:
            return None
        for _ in range(iters):
            if np.linalg.norm(F) < tol_km:
                return dv
            Jm = np.zeros((3, 3))
            for j in range(3):
                e = np.zeros(3); e[j] = h
                Fj = self.miss(dv + e, T)
                if Fj is None:
                    return None
                Jm[:, j] = (Fj - F) / h
            try:
                step = -np.linalg.solve(Jm, F)
            except np.linalg.LinAlgError:
                return None
            n = np.linalg.norm(step)
            if n > max_step:
                step *= max_step / n
            lam = 1.0
            while lam > 1 / 64:
                Fn = self.miss(dv + lam * step, T)
                if Fn is not None and np.linalg.norm(Fn) < np.linalg.norm(F):
                    dv, F = dv + lam * step, Fn
                    break
                lam /= 2
            else:
                return None
        return dv if np.linalg.norm(F) < tol_km else None


def optimise(row, tli_date, days=(-1, 0, 1), dT=(-48, 49, 6), mode="typical", log=print):
    best = None
    for dd in days:
        tli = tday(tli_date) + dd
        date = neo.date(tli)
        try:
            sol = neo_t3.build(row, date, mode)
        except RuntimeError as e:
            log(row["pdes"], date, "no TLI state:", e); continue
        T0 = sol["encounter_epoch_jd_tdb"] - J0.jd
        ast = neo.NBodyAsteroid(row, t_end=T0 + 80, t_start=min(tli - 30, -800))
        field = Field(tli - 2, T0 + 60)
        shot = Shot(sol, ast, field)
        Ts = T0 + np.arange(*dT, dtype=float)
        guess = np.zeros(3)
        found = []
        for T in Ts:  # continuation along the encounter date
            dv = shot.solve(T, guess)
            if dv is None:
                dv = shot.solve(T, np.zeros(3))
            if dv is not None:
                guess = dv
                found.append((float(np.linalg.norm(dv)), float(T), dv))
        if not found:
            log(row["pdes"], date, "no converged encounter dates"); continue
        c, T, dv = min(found, key=lambda x: x[0])
        # local refinement of T in 1-day steps around the best grid point
        for T2 in T + np.arange(-5, 6, 1.0):
            dv2 = shot.solve(T2, dv)
            if dv2 is not None and np.linalg.norm(dv2) < c:
                c, T, dv = float(np.linalg.norm(dv2)), float(T2), dv2
        log(f"{row['pdes']} TLI {date}: best push {c*1000:.1f} m/s, encounter {neo.date(T)}, {shot.calls} propagations")
        if best is None or c < best["push_ms"] / 1000:
            pa, va = ast.state(np.array([T]))
            p_sc = shot.fly(dv, T)
            best = dict(asteroid=row["pdes"], mode=mode, tli_date=date, survey_cost_ms=sol["survey_cost_ms"],
                        push_ms=round(c * 1000, 2), burn_eme2000_kms=[float(x) for x in dv],
                        burn_epoch_jd_tdb=float(J0.jd + shot.t1), encounter_epoch_jd_tdb=float(J0.jd + T),
                        asteroid_pos_sun_eme2000_km=[float(x) for x in pa[0]],
                        miss_km=float(np.linalg.norm(p_sc - pa[0])), host=sol)
    return best


def write_gmat(best, path, report_name="results.txt", tol_km=100.0):
    """GMAT script seeded with the optimised burn (Earth-centred MJ2000 axes)."""
    sol = dict(best["host"])
    sol["encounter_epoch_jd_tdb"] = best["encounter_epoch_jd_tdb"]
    sol["asteroid_pos_sun_eme2000_km"] = best["asteroid_pos_sun_eme2000_km"]
    text = neo_t3.write_script(sol, path, report_name, tol_km).read_text()
    bx, by, bz = best["burn_eme2000_kms"]
    text = text.replace("TCM.Axes = VNB;", "TCM.Axes = MJ2000Eq;")
    text = text.replace("Vary DC(TCM.Element1 = 0,", f"Vary DC(TCM.Element1 = {bx!r},")
    text = text.replace("Vary DC(TCM.Element2 = 0,", f"Vary DC(TCM.Element2 = {by!r},")
    text = text.replace("Vary DC(TCM.Element3 = 0,", f"Vary DC(TCM.Element3 = {bz!r},")
    Path(path).write_text(text)
    return Path(path)


TARGETS = [("2026 AC4", "2027-04-19"), ("2026 FU", "2028-06-30"), ("2026 HT", "2031-07-30"),
           ("2026 RK15", "2031-10-27"), ("2026 EL2", "2031-05-05"), ("2026 FJ", "2027-07-30")]


def main(names=None, outdir="neo_opt", sbdb="data/neo/new_neos.json"):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    rows = {r["pdes"]: r for r in neo.load_sbdb(sbdb)}
    for name, date in TARGETS:
        if names and name not in names:
            continue
        b = optimise(rows[name], date, log=lambda *a: print(*a, flush=True))
        tag = name.replace(" ", "_")
        if b is None:
            (out / f"{tag}.json").write_text(json.dumps(dict(asteroid=name, error="no full-gravity solution found")))
            continue
        (out / f"{tag}.json").write_text(json.dumps(b, indent=1))
        write_gmat(b, out / f"{tag}.script")
        print(json.dumps({k: v for k, v in b.items() if k != "host"}), flush=True)


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)


def run_gmat(indir="data/neo/opt", outdir="neo_gmat_opt"):
    """Fly every optimised solution in GMAT, starting the corrector from our burn."""
    from . import gmat
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    summary = []
    for sp in sorted(Path(indir).glob("*.script")):
        sol = json.loads(sp.with_suffix(".json").read_text())
        rec = dict(asteroid=sol["asteroid"], tli_date=sol["tli_date"], survey_cost_ms=sol["survey_cost_ms"],
                   full_gravity_push_ms=sol["push_ms"])
        try:
            rep = gmat.run_script(sp, out / sp.stem)
            rows = gmat._parse(rep)
            (t0, a), (t3, d) = rows[0], rows[-1]
            rec.update(gmat_host_c3=round(a[1], 3), gmat_push_ms=round(d[0], 2), gmat_miss_km=round(d[1], 1),
                       gmat_encounter=t3.isoformat())
        except Exception as e:
            import traceback
            (out / f"{sp.stem}_error.txt").write_text(traceback.format_exc())
            rec.update(error=repr(e)[:400])
        summary.append(rec)
        print(rec, flush=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary
