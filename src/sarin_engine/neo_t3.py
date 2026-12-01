"""Trust level T3 for the lunar-rideshare asteroid survey: rebuild one survey solution as a real
trajectory and fly it in NASA's open source GMAT.

1. From the survey model, take the chosen launch day and host approach direction, the lunar flyby
   and the Lambert arc to the asteroid.
2. Build the lunar periapsis state of an unpowered flyby that turns the incoming path toward the
   asteroid, then integrate backwards with the Sun's and Moon's pull to the host's trans-lunar
   injection (TLI) point near Earth. The host is checked: its C3 must stay near -1.9 km^2/s^2.
3. GMAT starts from that TLI state, flies through the lunar flyby with full DE421 gravity, and
   targets one correction burn 3 days after the flyby so the spacecraft reaches the asteroid's
   position (from the n-body asteroid path) on the encounter date. The size of that burn is the
   small satellite's own push in GMAT; we compare it with the survey's number.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import neo
from .core import DAY, J0, RE, RM, lambert, muE, muM, r0
from .fb import perigee_back
from .fullmodel import Bodies
from .lunar import vel_for_asym
from .search421 import tday
E = neo.E
from . import eph421

MJD_GMAT0 = 2430000.0  # GMAT ModJulian = JD - 2430000.0


def geometry(ast, tli: float, mode: str = "typical", c3: float = neo.C3_HOST):
    """Survey solution for one launch day: flyby time, incoming and outgoing Moon-relative velocities."""
    tf = float(neo.flyby_time(np.array([tli]), c3)[0])
    rM, vM = neo.moon_geo(np.array([tf])); rM, vM = rM[0], vM[0]
    rn = np.linalg.norm(rM); rh = rM / rn
    te = tf + 3.0
    pe, ve = E.earth(np.full(len(neo.TOF), te))
    pa, va = ast.state(te + neo.TOF)
    V1, V2 = lambert(pe, pa, neo.TOF * DAY)
    Vreq = V1 - ve
    arr = np.linalg.norm(V2 - va, axis=1)
    good = np.isfinite(Vreq).all(1) & np.isfinite(arr) & (arr <= neo.VINF_FLYBY_MAX)
    Vreq = np.where(good[:, None], Vreq, 1.0)
    vel, val, _ = vel_for_asym(rM, Vreq)
    val &= good[:, None]
    w = (vel - vM).reshape(-1, 3); vo = np.linalg.norm(w, axis=-1)
    vp = np.sqrt(c3 + 2 * muE / r0); vtot = np.sqrt(c3 + 2 * muE / rn); vt = r0 * vp / rn
    vr = np.sqrt(vtot ** 2 - vt ** 2)
    e1 = np.cross(rh, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(rh, e1)
    td = np.cos(neo.PSI)[:, None] * e1 + np.sin(neo.PSI)[:, None] * e2
    win = vr * rh + vt * td - vM
    vi = np.linalg.norm(win, axis=-1)
    cosa = (win @ w.T) / (vi[:, None] * vo[None, :] + 1e-12)
    al = np.arccos(np.clip(cosa, -1, 1))
    dcap = np.arcsin(1 / (1 + neo.RPF * vi ** 2 / muM))[:, None] + np.arcsin(1 / (1 + neo.RPF * vo ** 2 / muM))[None, :]
    dvp = np.abs(np.sqrt(vo ** 2 + 2 * muM / neo.RPF)[None, :] - np.sqrt(vi ** 2 + 2 * muM / neo.RPF)[:, None])
    extra = np.where(al > dcap, 2 * vo[None, :] * np.sin((al - dcap) / 2), 0)
    cf = np.where(val.reshape(-1)[None, :], dvp + extra, np.inf)
    per_psi = cf.min(1)
    if mode == "best":
        p = int(np.argmin(per_psi))
    else:  # the approach direction whose cost is the median over directions: a host you don't choose
        fin = np.isfinite(per_psi)
        med = np.median(per_psi[fin])
        p = int(np.flatnonzero(fin)[np.argmin(np.abs(per_psi[fin] - med))])
    m = int(np.argmin(cf[p]))
    k = m // 4
    return dict(tli=tli, tf=tf, rM=rM, vM=vM, win=win[p], wout=w[m], tof=float(neo.TOF[k]),
                arr_kms=float(arr[k]), cost_kms=float(cf[p, m]), psi_deg=float(np.degrees(neo.PSI[p])),
                t_enc=tf + 3.0 + float(neo.TOF[k]))


def periapsis_state(g):
    """Unpowered lunar flyby that turns the incoming direction toward the outgoing one (mean speed)."""
    win, wout = g["win"], g["wout"]
    vi, vo = np.linalg.norm(win), np.linalg.norm(wout)
    v = 0.5 * (vi + vo)
    ui, uo = win / vi, wout / vo
    d = np.arccos(np.clip(ui @ uo, -1, 1))
    rpm = muM / v ** 2 * (1 / np.sin(d / 2) - 1) if d > 1e-6 else 1e6
    rpm = max(rpm, RM + 100.0)  # GMAT's correction burn absorbs any turn the Moon cannot give
    phat = (ui - uo) / np.linalg.norm(ui - uo)
    vpm = np.sqrt(v ** 2 + 2 * muM / rpm)
    vdir = (ui + uo) / np.linalg.norm(ui + uo)
    return g["rM"] + rpm * phat, g["vM"] + vpm * vdir, rpm - RM


def build(row: dict, tli_date: str, mode: str = "typical"):
    tli = tday(tli_date)
    ast = neo.NBodyAsteroid(row, t_end=tli + 900, t_start=min(tli - 30, -800))
    g = geometry(ast, tli, mode)
    rp, vp, alt = periapsis_state(g)
    B = Bodies(g["tf"] - 12, g["tf"] + 5)
    pb = perigee_back(g["tf"], rp, vp, B, maxd=9.0)
    if pb is None:
        raise RuntimeError("could not trace the flyby back to a perigee")
    tl, y = pb
    rl = np.linalg.norm(y[:3]); C3 = float(y[3:] @ y[3:] - 2 * muE / rl)
    pa, _ = ast.state(np.array([g["t_enc"]]))
    return dict(asteroid=row["pdes"], mode=mode, survey_cost_ms=round(g["cost_kms"] * 1000, 1),
                psi_deg=g["psi_deg"], tli_epoch_jd_tdb=float(J0.jd + tl), perigee_alt_km=float(rl - RE),
                host_c3=C3, state_eme2000_km_kms=[float(v) for v in y],
                flyby_epoch_jd_tdb=float(J0.jd + g["tf"]), flyby_alt_model_km=float(alt),
                tcm_epoch_offset_days=3.0, encounter_epoch_jd_tdb=float(J0.jd + g["t_enc"]),
                asteroid_pos_sun_eme2000_km=[float(v) for v in pa[0]], flyby_speed_kms=g["arr_kms"])


def write_script(sol: dict, path: str | Path, report_name: str = "results.txt", tol_km: float = 100.0) -> Path:
    x, y, z, vx, vy, vz = sol["state_eme2000_km_kms"]
    ax, ay, az = sol["asteroid_pos_sun_eme2000_km"]
    tli_mjd = sol["tli_epoch_jd_tdb"] - MJD_GMAT0
    enc_mjd = sol["encounter_epoch_jd_tdb"] - MJD_GMAT0
    text = f"""% Sarin Engine lunar-rideshare check: {sol['asteroid']} ({sol['mode']} host). Generated; do not edit by hand.
% Starts at the host's trans-lunar injection, flies the lunar flyby in full DE421 gravity, then targets one
% correction burn 3 days after the flyby to reach the asteroid's position on the encounter date.
SolarSystem.EphemerisSource = 'DE421';

Create Spacecraft Sat;
Sat.DateFormat = TDBModJulian;
Sat.Epoch = '{tli_mjd:.10f}';
Sat.CoordinateSystem = EarthMJ2000Eq;
Sat.DisplayStateType = Cartesian;
Sat.X = {x!r};
Sat.Y = {y!r};
Sat.Z = {z!r};
Sat.VX = {vx!r};
Sat.VY = {vy!r};
Sat.VZ = {vz!r};
Sat.DryMass = 25;

Create ForceModel NearEarthFM;
NearEarthFM.CentralBody = Earth;
NearEarthFM.PointMasses = {{Earth, Luna, Sun}};
NearEarthFM.Drag = None;
NearEarthFM.SRP = Off;

Create ForceModel DeepSpaceFM;
DeepSpaceFM.CentralBody = Sun;
DeepSpaceFM.PointMasses = {{Sun, Earth, Luna, Venus, Mars, Jupiter, Saturn}};
DeepSpaceFM.Drag = None;
DeepSpaceFM.SRP = Off;

Create Propagator NearEarthProp;
NearEarthProp.FM = NearEarthFM;
NearEarthProp.Type = PrinceDormand78;
NearEarthProp.InitialStepSize = 30;
NearEarthProp.Accuracy = 1e-12;
NearEarthProp.MinStep = 0;
NearEarthProp.MaxStep = 1800;

Create Propagator DeepSpaceProp;
DeepSpaceProp.FM = DeepSpaceFM;
DeepSpaceProp.Type = PrinceDormand78;
DeepSpaceProp.InitialStepSize = 600;
DeepSpaceProp.Accuracy = 1e-12;
DeepSpaceProp.MinStep = 0;
DeepSpaceProp.MaxStep = 86400;

Create CoordinateSystem SunMJ2000Eq;
SunMJ2000Eq.Origin = Sun;
SunMJ2000Eq.Axes = MJ2000Eq;

Create ImpulsiveBurn TCM;
TCM.CoordinateSystem = Local;
TCM.Origin = Earth;
TCM.Axes = VNB;
TCM.Element1 = 0;
TCM.Element2 = 0;
TCM.Element3 = 0;
TCM.DecrementMass = false;

Create DifferentialCorrector DC;
DC.ShowProgress = true;
DC.ReportStyle = Normal;
DC.MaximumIterations = 80;
DC.DerivativeMethod = CentralDifference;

Create ReportFile Results;
Results.Filename = '{report_name}';
Results.WriteHeaders = false;

Create Variable tcmSize dX dY dZ miss;

BeginMissionSequence;

Report Results Sat.TDBGregorian Sat.Earth.Altitude Sat.Earth.C3Energy Sat.EarthMJ2000Eq.INC;
Propagate NearEarthProp(Sat) {{Sat.Luna.Periapsis}};
Report Results Sat.TDBGregorian Sat.Luna.Altitude Sat.Earth.C3Energy Sat.Luna.RMAG;
Propagate NearEarthProp(Sat) {{Sat.ElapsedDays = 3.0}};
Report Results Sat.TDBGregorian Sat.Earth.RMAG Sat.Earth.C3Energy Sat.Earth.RMAG;

Target DC {{SolveMode = Solve, ExitMode = SaveAndContinue}};
   Vary DC(TCM.Element1 = 0, {{Perturbation = 1e-5, MaxStep = 0.01, Lower = -0.5, Upper = 0.5}});
   Vary DC(TCM.Element2 = 0, {{Perturbation = 1e-5, MaxStep = 0.01, Lower = -0.5, Upper = 0.5}});
   Vary DC(TCM.Element3 = 0, {{Perturbation = 1e-5, MaxStep = 0.01, Lower = -0.5, Upper = 0.5}});
   Maneuver TCM(Sat);
   Propagate DeepSpaceProp(Sat) {{Sat.TDBModJulian = {enc_mjd:.10f}}};
   dX = Sat.SunMJ2000Eq.X - {ax!r};
   dY = Sat.SunMJ2000Eq.Y - {ay!r};
   dZ = Sat.SunMJ2000Eq.Z - {az!r};
   Achieve DC(dX = 0, {{Tolerance = {tol_km}}});
   Achieve DC(dY = 0, {{Tolerance = {tol_km}}});
   Achieve DC(dZ = 0, {{Tolerance = {tol_km}}});
EndTarget;

tcmSize = sqrt(TCM.Element1^2 + TCM.Element2^2 + TCM.Element3^2) * 1000;
miss = sqrt(dX^2 + dY^2 + dZ^2);
Report Results Sat.TDBGregorian tcmSize miss Sat.Sun.RMAG;
"""
    path = Path(path)
    path.write_text(text)
    return path


TARGETS = [("2026 AC4", "2027-04-19"), ("2026 FU", "2028-06-30"), ("2026 HT", "2031-07-30")]


def main(outdir: str = "neo_gmat", sbdb: str = "data/neo/new_neos.json", run: bool = True):
    from . import gmat
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    rows = {r["pdes"]: r for r in neo.load_sbdb(sbdb)}
    summary = []
    for name, date in TARGETS:
        sol = None
        for mode in ("typical", "best"):
            try:
                sol = build(rows[name], date, mode); break
            except RuntimeError as e:
                print(name, mode, "skipped:", e, flush=True)
        if sol is None:
            summary.append(dict(asteroid=name, error="no perigee found for the survey geometry")); continue
        tag = name.replace(" ", "_")
        (out / f"{tag}_solution.json").write_text(json.dumps(sol, indent=1))
        script = write_script(sol, out / f"{tag}.script")
        rec = dict(asteroid=name, mode=sol["mode"], survey_cost_ms=sol["survey_cost_ms"], host_c3=round(sol["host_c3"], 3),
                   perigee_alt_km=round(sol["perigee_alt_km"], 1))
        if run:
            try:
                rep = gmat.run_script(script, out / tag)
            except Exception as e:
                import traceback
                (out / f"{tag}_error.txt").write_text(traceback.format_exc())
                rec.update(error=repr(e)[:500]); summary.append(rec); print(rec, flush=True)
                (out / "summary.json").write_text(json.dumps(summary, indent=1))
                continue
            rows_ = gmat._parse(rep)
            (t0, a), (t1, b), _, (t3, d) = rows_[0], rows_[1], rows_[2], rows_[3]
            rec.update(gmat_host_c3=round(a[1], 3), gmat_flyby_alt_km=round(b[0], 1),
                       gmat_tcm_ms=round(d[0], 1), gmat_miss_km=round(d[1], 1), encounter=t3.isoformat())
        summary.append(rec)
        print(rec, flush=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    import sys
    main(run="--no-run" not in sys.argv)
