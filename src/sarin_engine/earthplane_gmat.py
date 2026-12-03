"""T3 for the Earth-orbit plane-change cases: re-fly each optimised trajectory in NASA's open source
GMAT (SPICE mode, same DE442 kernel, Earth/Moon/Sun point masses) from the state just after the
translunar burn, with no correction burn, and apply the gates declared in
data/earthplane/PROTOCOL.md before any GMAT run.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

from . import ephem
from .gmat import _gmat_epoch, run_script, R_MOON_ENGINE

MU_E = 398600.4418
R_GEO = 42164.17

TOL_PERILUNE_TIME_S = 1.0
TOL_PERILUNE_ALT_KM = 1.0
TOL_PERIGEE_RADIUS_KM = 5.0
TOL_INC_DEG = 0.05
TOL_INSERTION_MS = 1.0


def write_script(sol: dict, path: str | Path, report_name: str = "results.txt") -> Path:
    from .earthplane import state_on_millisecond
    epoch, (x, y, z, vx, vy, vz) = state_on_millisecond(sol)
    text = f"""% Sarin Engine, Earth-orbit plane change case {sol['case']}. Generated; do not edit by hand.
% Starts just after the translunar burn, coasts through the lunar flyby to the first Earth perigee.
% No correction burn. The insertion burn is computed from the reported perigee state.
{ephem.gmat_solar_system()}

Create Spacecraft Sat;
Sat.DateFormat = TDBGregorian;
Sat.Epoch = '{_gmat_epoch(epoch)}';
Sat.CoordinateSystem = EarthMJ2000Eq;
Sat.DisplayStateType = Cartesian;
Sat.X = {x!r};
Sat.Y = {y!r};
Sat.Z = {z!r};
Sat.VX = {vx!r};
Sat.VY = {vy!r};
Sat.VZ = {vz!r};
Sat.DryMass = 1000;

Create ForceModel NearEarthFM;
NearEarthFM.CentralBody = Earth;
NearEarthFM.PointMasses = {{Earth, Luna, Sun}};
NearEarthFM.Drag = None;
NearEarthFM.SRP = Off;
NearEarthFM.ErrorControl = RSSStep;

Create Propagator NearEarthProp;
NearEarthProp.FM = NearEarthFM;
NearEarthProp.Type = PrinceDormand78;
NearEarthProp.InitialStepSize = 30;
NearEarthProp.Accuracy = 1e-13;
NearEarthProp.MinStep = 0;
NearEarthProp.MaxStep = 1800;

Create ReportFile Results;
Results.Filename = '{report_name}';
Results.WriteHeaders = false;
Results.Precision = 16;

BeginMissionSequence;

Report Results Sat.TDBGregorian Sat.Earth.RMAG Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.VMAG;
Propagate NearEarthProp(Sat) {{Sat.Luna.Periapsis}};
Report Results Sat.TDBGregorian Sat.Luna.RMAG Sat.Earth.RMAG;
Propagate NearEarthProp(Sat) {{Sat.Earth.Periapsis}};
Report Results Sat.TDBGregorian Sat.Earth.RMAG Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.X Sat.EarthMJ2000Eq.Y Sat.EarthMJ2000Eq.Z Sat.EarthMJ2000Eq.VX Sat.EarthMJ2000Eq.VY Sat.EarthMJ2000Eq.VZ;
"""
    path = Path(path)
    path.write_text(text)
    return path


def _rows(report):
    rows = []
    for line in Path(report).read_text().splitlines():
        tok = line.split()
        if len(tok) < 5:
            continue
        t = datetime.strptime(" ".join(tok[:4]), "%d %b %Y %H:%M:%S.%f")
        rows.append((t, [float(v) for v in tok[4:]]))
    return rows


def insertion_from_state(r, v, target_deg):
    rn = math.sqrt(sum(a * a for a in r))
    rh = [a / rn for a in r]
    zs = 1.0 if target_deg < 90 else -1.0
    t = [-zs * rh[1], zs * rh[0], 0.0]          # z x rh
    tn = math.sqrt(sum(a * a for a in t))
    vc = math.sqrt(MU_E / rn)
    vcirc = [vc * a / tn for a in t]
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(vcirc, v)))


def check(sol: dict, report: str | Path) -> dict:
    r = _rows(report)
    if len(r) < 3:
        raise RuntimeError(f"GMAT report has {len(r)} rows, expected 3: {report}")
    (t0, a), (t1, b), (t2, c) = r[0], r[1], r[2]
    dt_pl = (t1 - datetime.fromisoformat(sol["perilune_epoch_tdb"][:26])).total_seconds()
    alt_g = b[0] - R_MOON_ENGINE
    rp_g, inc_g = c[0], c[1]
    ins_g = insertion_from_state(c[2:5], c[5:8], sol["target_inc_deg"]) * 1000
    dt_pg = (t2 - datetime.fromisoformat(sol["perigee_epoch_tdb"][:26])).total_seconds()
    inc_err = abs(inc_g - sol["target_inc_deg"])
    out = dict(
        case=sol["case"],
        perilune_time_diff_s=round(dt_pl, 4),
        perilune_alt_gmat_km=round(alt_g, 4), perilune_alt_engine_km=round(sol["perilune_alt_km"], 4),
        perigee_time_diff_s=round(dt_pg, 3),
        perigee_radius_gmat_km=round(rp_g, 4), perigee_radius_engine_km=round(sol["perigee_radius_km"], 4),
        final_inc_gmat_deg=round(inc_g, 5), final_inc_engine_deg=round(sol["final_inc_deg"], 5),
        insertion_gmat_ms=round(ins_g, 3), insertion_engine_ms=round(sol["dv_insertion_ms"], 3),
    )
    out["gates"] = {
        "perilune_time": abs(dt_pl) <= TOL_PERILUNE_TIME_S,
        "perilune_altitude": abs(alt_g - sol["perilune_alt_km"]) <= TOL_PERILUNE_ALT_KM,
        "perigee_radius": abs(rp_g - sol["perigee_radius_km"]) <= TOL_PERIGEE_RADIUS_KM,
        "final_inclination": inc_err <= TOL_INC_DEG,
        "insertion_burn": abs(ins_g - sol["dv_insertion_ms"]) <= TOL_INSERTION_MS,
    }
    out["passed"] = all(out["gates"].values())
    out["trust"] = "T3" if out["passed"] else "T2"
    return out


def verify_all(indir="data/earthplane", outdir="earthplane_gmat"):
    results = {}
    for f in sorted(Path(indir).glob("*.json")):
        sol = json.loads(f.read_text())
        if "case" not in sol:
            continue
        wd = Path(outdir) / sol["case"]
        wd.mkdir(parents=True, exist_ok=True)
        script = write_script(sol, wd / f"{sol['case']}.script")
        try:
            rep = run_script(script, wd)
            res = check(sol, rep)
        except Exception as exc:  # report, don't hide
            res = dict(case=sol["case"], error=str(exc)[-2000:], passed=False, trust="T2")
        (wd / "check.json").write_text(json.dumps(res, indent=2))
        results[sol["case"]] = res
        print(json.dumps(res, indent=2))
    Path(outdir, "summary.json").write_text(json.dumps(results, indent=2))
    return results
