"""Independent verification in NASA GMAT.

write_script() turns any engine solution (post-departure-burn state) into a GMAT script.
run_script() runs it through GMAT's Python interface (via the gmat-run package) when a
GMAT install is available (GMAT_ROOT). check() compares GMAT's numbers with the engine's
and applies the fixed tolerance gates. No API keys are involved anywhere in this module.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from importlib import resources
from pathlib import Path

from . import ephem

MU_MARS = 42828.37
R_MOON_ENGINE = 1737.4  # km, same as core.RM
R_MARS = 3389.5

# Fixed gates (design doc, Section 3.4)
TOL_FLYBY_TIME_S = 1.0
TOL_FLYBY_ALT_KM = 1.0
TOL_DEPARTURE_DV_MS = 1.0
MAX_CORRECTION_MS = 10.0
MARS_ALT_RANGE_KM = (200.0, 400.0)


def solutions() -> dict:
    return json.loads(resources.files("sarin_engine").joinpath("data/sarin_windows.json").read_text())


def _gmat_epoch(iso: str) -> str:
    """'2035-06-25T08:01:37.401' -> '25 Jun 2035 08:01:37.401' (GMAT TDBGregorian)."""
    d = datetime.fromisoformat(iso)
    return d.strftime("%d %b %Y %H:%M:%S.") + f"{d.microsecond // 1000:03d}"


def bplane_radius(vinf_kms: float, alt_km: float = 300.0) -> float:
    rp = R_MARS + alt_km
    return rp * math.sqrt(1 + 2 * MU_MARS / (rp * vinf_kms**2))


def write_script(sol: dict, path: str | Path, target_alt_km: float = 300.0, report_name: str = "results.txt") -> Path:
    t_dep = datetime.fromisoformat(sol["tli_epoch_tdb"])
    direct = not sol.get("flyby_epoch_tdb")        # a direct launch (no lunar flyby): coast 1.5 days instead
    t_fb = t_dep + timedelta(days=1.5) if direct else datetime.fromisoformat(sol["flyby_epoch_tdb"])
    t_arr = datetime.fromisoformat(sol["mars_arrival_tdb"])
    cruise_days = (t_arr - t_fb).total_seconds() / 86400 - 3.0 - 1.5 - 25.0
    B = bplane_radius(sol["arrival_vinf_kms"], target_alt_km)
    x, y, z, vx, vy, vz = sol["state_eme2000_km_kms"]
    text = f"""% Sarin Engine verification script, window {sol['window']}. Generated; do not edit by hand.
% Starts from the state just after the departure burn, coasts to lunar periapsis, applies one
% correction burn 3 days after the flyby and targets a Mars B-plane radius of {B:.0f} km
% (periapsis about {target_alt_km:.0f} km at v_inf {sol['arrival_vinf_kms']:.2f} km/s).
{ephem.gmat_solar_system()}

Create Spacecraft Sat;
Sat.DateFormat = TDBGregorian;
Sat.Epoch = '{_gmat_epoch(sol['tli_epoch_tdb'])}';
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

Create ForceModel DeepSpaceFM;
DeepSpaceFM.CentralBody = Sun;
DeepSpaceFM.PointMasses = {{Sun, Earth, Luna, Mars, Jupiter, Venus}};
DeepSpaceFM.Drag = None;
DeepSpaceFM.SRP = Off;
DeepSpaceFM.ErrorControl = RSSStep;

Create ForceModel NearMarsFM;
NearMarsFM.CentralBody = Mars;
NearMarsFM.PointMasses = {{Mars, Sun}};
NearMarsFM.Drag = None;
NearMarsFM.SRP = Off;
NearMarsFM.ErrorControl = RSSStep;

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

Create Propagator NearMarsProp;
NearMarsProp.FM = NearMarsFM;
NearMarsProp.Type = PrinceDormand78;
NearMarsProp.InitialStepSize = 600;
NearMarsProp.Accuracy = 1e-12;
NearMarsProp.MinStep = 0;
NearMarsProp.MaxStep = 86400;

Create CoordinateSystem MarsInertial;
MarsInertial.Origin = Mars;
MarsInertial.Axes = BodyInertial;

Create ImpulsiveBurn TCM;
TCM.CoordinateSystem = Local;
TCM.Origin = Sun;
TCM.Axes = VNB;
TCM.Element1 = 0;
TCM.Element2 = 0;
TCM.Element3 = 0;
TCM.DecrementMass = false;

Create DifferentialCorrector DC;
DC.ShowProgress = true;
DC.ReportStyle = Normal;
DC.MaximumIterations = 60;
DC.DerivativeMethod = CentralDifference;

Create ReportFile Results;
Results.Filename = '{report_name}';
Results.WriteHeaders = false;

Create Variable vCirc dvBurn tcmSize;

BeginMissionSequence;

vCirc = sqrt(398600.4418 / Sat.Earth.RMAG);
dvBurn = (Sat.EarthMJ2000Eq.VMAG - vCirc) * 1000;
Report Results Sat.TDBGregorian Sat.Earth.Altitude Sat.EarthMJ2000Eq.INC dvBurn Sat.Earth.C3Energy;

Propagate NearEarthProp(Sat) {{{"Sat.ElapsedDays = 1.5" if direct else "Sat.Luna.Periapsis"}}};
Report Results Sat.TDBGregorian Sat.Luna.Altitude Sat.Luna.RMAG Sat.Earth.C3Energy;

Propagate NearEarthProp(Sat) {{Sat.ElapsedDays = 3.0}};
Report Results Sat.TDBGregorian Sat.Earth.RMAG Sat.Earth.C3Energy;

Target DC {{SolveMode = Solve, ExitMode = SaveAndContinue}};
   Vary DC(TCM.Element1 = 0, {{Perturbation = 1e-5, MaxStep = 0.02, Lower = -1, Upper = 1}});
   Vary DC(TCM.Element2 = 0, {{Perturbation = 1e-5, MaxStep = 0.02, Lower = -1, Upper = 1}});
   Vary DC(TCM.Element3 = 0, {{Perturbation = 1e-5, MaxStep = 0.02, Lower = -1, Upper = 1}});
   Maneuver TCM(Sat);
   Propagate NearEarthProp(Sat) {{Sat.ElapsedDays = 1.5}};
   Propagate DeepSpaceProp(Sat) {{Sat.ElapsedDays = {cruise_days:.1f}}};
   Propagate DeepSpaceProp(Sat) {{Sat.Mars.RMAG = 600000, Sat.ElapsedDays = 60}};
   Propagate NearMarsProp(Sat) {{Sat.Mars.Periapsis, Sat.ElapsedDays = 10}};
   Achieve DC(Sat.MarsInertial.BdotT = 0, {{Tolerance = 50}});
   Achieve DC(Sat.MarsInertial.BdotR = {-B:.1f}, {{Tolerance = 50}});
EndTarget;

tcmSize = sqrt(TCM.Element1^2 + TCM.Element2^2 + TCM.Element3^2) * 1000;
Report Results Sat.TDBGregorian Sat.Mars.Altitude Sat.Mars.RMAG Sat.MarsInertial.VMAG tcmSize;
"""
    path = Path(path)
    path.write_text(text)
    return path


_RUNNER = """
import json, sys
from gmat_run import Mission
res = Mission.load(sys.argv[1]).run(working_dir=sys.argv[2], overwrite=True)
print("SARIN_REPORT=" + json.dumps(str(res.report_paths["Results"])))
"""


def _spice_error_file() -> Path | None:
    """Where GMAT tells NASA's SPICE library to write its error log: OUTPUT_PATH/GMATSpiceKernelError.txt."""
    import os
    root = os.environ.get("GMAT_ROOT")
    if not root:
        return None
    bin_dir = Path(root) / "bin"
    out = None
    for name in ("api_startup_file.txt", "gmat_startup_file.txt"):
        f = bin_dir / name
        if f.is_file():
            for line in f.read_text(errors="ignore").splitlines():
                s = line.split("#", 1)[0].strip()
                if s.startswith("OUTPUT_PATH") and "=" in s:
                    out = s.split("=", 1)[1].strip()
                    break
        if out:
            break
    p = Path(out or "../output/")
    if not p.is_absolute():
        p = (bin_dir / p).resolve()
    return p / "GMATSpiceKernelError.txt"


def _move(src: Path | None, dst: Path) -> None:
    import shutil
    if src is not None and src.is_file():
        shutil.move(str(src), str(dst))


def run_script(script: str | Path, working_dir: str | Path) -> Path:
    """Run a GMAT script headless; return the path of its report file. Needs GMAT + gmat-run.

    In SPICE mode GMAT checks each planet's data at the start of the kernel's coverage, lands a hair
    before it, and SPICE logs a harmless SPKINSUFFDATA warning to OUTPUT_PATH/GMATSpiceKernelError.txt.
    The first run creates that file; on any later run SPICE cannot reopen it and aborts the process
    after the mission has finished. So the file is moved into each run's folder (before the run, if an
    earlier tool left one, and after it), and each script runs in its own process."""
    import subprocess
    import sys

    working_dir = Path(working_dir)
    working_dir.mkdir(parents=True, exist_ok=True)
    err = _spice_error_file()
    _move(err, working_dir / "GMATSpiceKernelError.left_by_earlier_run.txt")
    p = subprocess.run([sys.executable, "-c", _RUNNER, str(script), str(working_dir)],
                       capture_output=True, text=True)
    _move(err, working_dir / "GMATSpiceKernelError.txt")
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith("SARIN_REPORT=")]
    if p.returncode != 0 or not lines:
        raise RuntimeError(f"GMAT run failed for {script}:\n--- stdout (start) ---\n{p.stdout[:3000]}\n--- stdout (end) ---\n{p.stdout[-1500:]}\n--- stderr ---\n{p.stderr[-3000:]}")
    return Path(json.loads(lines[-1].split("=", 1)[1]))


def _parse(report: str | Path) -> list[tuple[datetime, list[float]]]:
    rows = []
    for line in Path(report).read_text().splitlines():
        tok = line.split()
        if len(tok) < 5:
            continue
        t = datetime.strptime(" ".join(tok[:4]), "%d %b %Y %H:%M:%S.%f")
        rows.append((t, [float(v) for v in tok[4:]]))
    return rows


@dataclass
class Check:
    window: str
    departure_dv_ms_gmat: float
    departure_dv_ms_engine: float
    flyby_time_diff_s: float
    flyby_alt_gmat_km: float
    flyby_alt_engine_km: float
    correction_ms: float
    mars_alt_km: float
    mars_arrival_gmat: str
    gates: dict

    @property
    def passed(self) -> bool:
        return all(self.gates.values())


def check(sol: dict, report: str | Path) -> Check:
    r = _parse(report)
    if len(r) < 4:
        raise RuntimeError(f"GMAT report has {len(r)} rows, expected 4: {report}")
    (t0, a), (t1, b), _, (t3, d) = r[0], r[1], r[2], r[3]
    dv_g = a[2]
    dv_e = sol["departure_dv_kms"] * 1000
    direct = not sol.get("flyby_epoch_tdb")
    dt = 0.0 if direct else (t1 - datetime.fromisoformat(sol["flyby_epoch_tdb"])).total_seconds()
    # Compare flyby distance from the Moon's centre, expressed as altitude with the engine's lunar radius.
    # GMAT's own Luna.Altitude uses a 1738.2 km radius, the engine 1737.4 km (IAU mean radius), which
    # would add a constant 0.8 km to every comparison without any difference in the trajectory.
    alt_g, alt_e = (b[1] - R_MOON_ENGINE, sol["flyby_altitude_km"]) if not direct else (b[1] - R_MOON_ENGINE, float("nan"))
    corr, malt = d[3], d[0]
    gates = {
        "departure_dv": abs(dv_g - dv_e) <= TOL_DEPARTURE_DV_MS,
        "flyby_time": abs(dt) <= TOL_FLYBY_TIME_S,
        "flyby_altitude": abs(alt_g - alt_e) <= TOL_FLYBY_ALT_KM,
        "correction": corr <= MAX_CORRECTION_MS,
        "mars_arrival": MARS_ALT_RANGE_KM[0] <= malt <= MARS_ALT_RANGE_KM[1],
    }
    if direct:                      # no flyby to check on a direct launch
        gates.pop("flyby_time"); gates.pop("flyby_altitude")
    return Check(sol["window"], round(dv_g, 3), round(dv_e, 3), round(dt, 4), round(alt_g, 3), round(alt_e, 3),
                 round(corr, 3), round(malt, 1), t3.isoformat(), gates)


REQUIRED_FIELDS = ("window", "tli_epoch_tdb", "state_eme2000_km_kms", "flyby_epoch_tdb", "mars_arrival_tdb",
                   "flyby_altitude_km", "arrival_vinf_kms", "departure_dv_kms")


def load_solution(path: str | Path) -> dict:
    """Read a solution from `sarin optimize` output (optimize_<year>.json) or a bare solution JSON."""
    d = json.loads(Path(path).read_text())
    sol = d.get("solution_for_gmat", d)
    missing = [k for k in REQUIRED_FIELDS if k not in sol]
    if missing:
        raise ValueError(f"{path} is not a Sarin Engine solution; missing {missing}")
    if len(sol["state_eme2000_km_kms"]) != 6:
        raise ValueError("state_eme2000_km_kms must have 6 numbers (x, y, z in km; vx, vy, vz in km/s)")
    return sol


def verify_solution(sol: dict, outdir: str | Path) -> Check:
    """Independent check of any engine solution in GMAT (needs GMAT_ROOT and gmat-run)."""
    w = str(sol["window"])
    outdir = Path(outdir) / w
    outdir.mkdir(parents=True, exist_ok=True)
    script = write_script(sol, outdir / f"sarin_{w}.script")
    report = run_script(script, outdir)
    c = check(sol, report)
    (outdir / "check.json").write_text(json.dumps({**asdict(c), "passed": c.passed}, indent=2))
    return c


def verify(window: str, outdir: str | Path) -> Check:
    """GMAT check of one of the published Sarin windows (2035, 2037, 2039, 2041)."""
    return verify_solution(solutions()[window], outdir)


# ---------------------------------------------------------------------------------------------
# Phasing loops (sarin loops): the same check, preceded by the loops flown forward in GMAT.
TOL_LOOP_PERIGEE_TIME_S = 60.0     # GMAT's arrival at the departure perigee vs the engine's
TOL_LOOP_PERIGEE_RADIUS_KM = 1.0


def _burn_true_anomaly_deg(sol: dict, case: dict, mu: float = 398600.4415) -> float:
    """True anomaly (deg) of the engine's pre-burn state on the loop orbit; negative before perigee."""
    import numpy as np
    y = np.array(sol["state_eme2000_km_kms"], float)
    r, v = y[:3], y[3:] - np.array(case["depart_dv_eme2000_kms"], float)
    h = np.cross(r, v); e = np.cross(v, h) / mu - r / np.linalg.norm(r)
    ta = float(np.degrees(np.arccos(np.clip(e @ r / (np.linalg.norm(e) * np.linalg.norm(r)), -1.0, 1.0))))
    return ta if r @ v >= 0 else -ta


def write_loop_script(sol: dict, case: dict, path: str | Path, target_alt_km: float = 300.0) -> Path:
    """GMAT script for a phasing-loop case from `sarin loops`: start at the launch perigee (after the
    launch burn), fly every loop with its apogee trim, apply the engine's departure burn (as a fixed
    EarthMJ2000Eq vector) at the last perigee, then run exactly the single-flyby check that follows."""
    base = dict(sol)
    write_script(base, path, target_alt_km)
    text = Path(path).read_text()
    x, y, z, vx, vy, vz = case["launch_state_eme2000_km_kms"]
    # replace the initial state and epoch with the launch perigee
    old_state = "\n".join(f"Sat.{k} = {v!r};" for k, v in zip(("X", "Y", "Z", "VX", "VY", "VZ"), sol["state_eme2000_km_kms"]))
    new_state = "\n".join(f"Sat.{k} = {v!r};" for k, v in zip(("X", "Y", "Z", "VX", "VY", "VZ"), (x, y, z, vx, vy, vz)))
    assert old_state in text
    text = text.replace(old_state, new_state)
    text = text.replace(f"Sat.Epoch = '{_gmat_epoch(sol['tli_epoch_tdb'])}';", f"Sat.Epoch = '{_gmat_epoch(case['launch_epoch_tdb'])}';")
    n = len(case["trims_forward_kms"])
    burns = []
    for i, t in enumerate(case["trims_forward_kms"], 1):
        tv, tn = (t, 0.0) if isinstance(t, (int, float)) else (t[0], t[1])
        burns.append(f"Create ImpulsiveBurn Trim{i};\nTrim{i}.CoordinateSystem = Local;\nTrim{i}.Origin = Earth;\n"
                     f"Trim{i}.Axes = VNB;\nTrim{i}.Element1 = {tv!r};\nTrim{i}.Element2 = {tn!r};\nTrim{i}.Element3 = 0;\n"
                     f"Trim{i}.DecrementMass = false;\n")
    dvx, dvy, dvz = case["depart_dv_eme2000_kms"]
    burns.append(f"Create ImpulsiveBurn Depart;\nDepart.CoordinateSystem = EarthMJ2000Eq;\nDepart.Element1 = {dvx!r};\n"
                 f"Depart.Element2 = {dvy!r};\nDepart.Element3 = {dvz!r};\nDepart.DecrementMass = false;\n")
    burns.append("Create ReportFile LoopResults;\nLoopResults.Filename = 'loops.txt';\nLoopResults.WriteHeaders = false;\n")
    burns.append("Create ReportFile DepartState;\nDepartState.Filename = 'depart_state.txt';\nDepartState.WriteHeaders = false;\n"
                 "DepartState.Precision = 16;\n")
    text = text.replace("Create Variable vCirc dvBurn tcmSize;", "\n".join(burns) + "\nCreate Variable vCirc dvBurn tcmSize;")
    seq = ["Report LoopResults Sat.TDBGregorian Sat.Earth.RMAG Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.VMAG;"]
    for i in range(1, n + 1):
        seq += ["Propagate NearEarthProp(Sat) {Sat.Earth.Apoapsis};",
                "Report LoopResults Sat.TDBGregorian Sat.Earth.RMAG Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.VMAG;",
                f"Maneuver Trim{i}(Sat);",
                "Propagate NearEarthProp(Sat) {Sat.Earth.Periapsis};",
                "Report LoopResults Sat.TDBGregorian Sat.Earth.RMAG Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.VMAG;"]
    # The engine's departure burn is at its stored departure state, which can sit a little past the loop orbit's
    # perigee (0.02 to 0.11 deg of true anomaly in the Phase 1 to 1d cases). Burning at the perigee itself put the
    # burn 2 to 13 km early and moved the lunar flyby by kilometres (Fable 5.2 Phase 1d check). So coast on to the
    # engine's burn point, located by the true anomaly of its pre-burn state on the loop orbit.
    ta = _burn_true_anomaly_deg(sol, case)
    if ta > 1e-4:
        seq += [f"Propagate NearEarthProp(Sat) {{Sat.Earth.TA = {ta!r}}};"]
    seq += ["Report DepartState Sat.TDBGregorian Sat.EarthMJ2000Eq.X Sat.EarthMJ2000Eq.Y Sat.EarthMJ2000Eq.Z "
            "Sat.EarthMJ2000Eq.VX Sat.EarthMJ2000Eq.VY Sat.EarthMJ2000Eq.VZ;",
            "Maneuver Depart(Sat);", ""]
    text = text.replace("BeginMissionSequence;\n", "BeginMissionSequence;\n\n" + "\n".join(seq), 1)
    text = text.replace("% Sarin Engine verification script", f"% Sarin Engine phasing-loop verification ({n} loop(s), launch {case['launch_date']}).\n% Sarin Engine verification script", 1)
    Path(path).write_text(text)
    return Path(path)


def check_loops(sol: dict, case: dict, report: str | Path, loop_report: str | Path) -> dict:
    """Gates for a loop case: GMAT reaches the departure perigee on time and at the right radius, and
    every single-flyby gate passes for the trajectory that follows."""
    rows = _parse_loop(loop_report)
    t_peri, r_peri = rows[-1][0], rows[-1][1][0]
    dt = (t_peri - datetime.fromisoformat(sol["tli_epoch_tdb"])).total_seconds()
    r_eng = math.sqrt(sum(v * v for v in sol["state_eme2000_km_kms"][:3]))
    c = check(sol, report)
    gates = {**c.gates,
             "loop_perigee_time": abs(dt) <= TOL_LOOP_PERIGEE_TIME_S,
             "loop_perigee_radius": abs(r_peri - r_eng) <= TOL_LOOP_PERIGEE_RADIUS_KM}
    v_minus_engine = math.sqrt(sum((a - b) ** 2 for a, b in zip(sol["state_eme2000_km_kms"][3:], case["depart_dv_eme2000_kms"])))
    speed_diff_mms = (rows[-1][1][2] - v_minus_engine) * 1e6     # GMAT vs engine speed at the departure perigee, before the burn
    explain = {}
    ds = Path(loop_report).parent / "depart_state.txt"
    if ds.exists() and sol.get("flyby_epoch_tdb"):
        try:
            explain = explain_flyby_miss(sol, case, ds, c.flyby_alt_gmat_km)
        except Exception as e:            # the explanation is a diagnostic, never a gate
            explain = {"error": f"{type(e).__name__}: {e}"}
    return {**asdict(c), "gates": gates, "passed": all(gates.values()), "n_loops": case["n_loops"],
            "flyby_miss_explanation": explain,
            "loop_perigee_speed_diff_mms": round(speed_diff_mms, 3),
            "launch_date": case["launch_date"], "loop_perigee_time_diff_s": round(dt, 3),
            "loop_perigee_radius_diff_km": round(r_peri - r_eng, 4),
            "apsis_rows": [[t.isoformat(), v] for t, v in rows]}


def explain_flyby_miss(sol: dict, case: dict, depart_state_file, alt_gmat_km: float) -> dict:
    """Diagnostic for a loop case's flyby-altitude gate (Phase 1d): GMAT's full state just before the departure
    burn is compared with the engine's, and the engine re-flies its own Sun-Earth-Moon model to the lunar flyby
    from GMAT's state (GMAT's epoch, the same burn). If that replay lands near GMAT's flyby altitude, the miss
    is the flyby's amplification of the small state differences built up over the loops, not a disagreement
    about the flyby leg. Also returns the along-track tweak of the departure burn (from GMAT's state) that
    restores the engine's flyby altitude."""
    import numpy as np
    from scipy.integrate import solve_ivp
    from scipy.optimize import brentq, minimize_scalar
    from .core import DAY
    from .fullmodel import Bodies, geo_rhs
    from .loops import _days
    tok = Path(depart_state_file).read_text().split()
    t_g = datetime.strptime(" ".join(tok[:4]), "%d %b %Y %H:%M:%S.%f")
    yg = np.array([float(v) for v in tok[4:10]])
    dv = np.array(case["depart_dv_eme2000_kms"])
    ye = np.array(sol["state_eme2000_km_kms"], float)
    re_, ve_pre = ye[:3], ye[3:] - dv
    te = _days(sol["tli_epoch_tdb"])
    tg = _days(t_g.isoformat())
    V = ve_pre / np.linalg.norm(ve_pre); N = np.cross(re_, ve_pre); N /= np.linalg.norm(N); Bv = np.cross(V, N)
    dr, dvv = yg[:3] - re_, yg[3:] - ve_pre
    tf = _days(sol["flyby_epoch_tdb"])
    B = Bodies(min(te, tg) - 0.5, tf + 1.5)
    f = geo_rhs(B)

    def flyby_alt(t0_days, y0):
        sol_ = solve_ivp(f, (t0_days * DAY, (tf + 1.0) * DAY), y0, method="DOP853", rtol=1e-12, atol=1e-9, dense_output=True)
        dist = lambda t: np.linalg.norm(sol_.sol(t)[:3] - B.m(t / DAY))
        ts = np.linspace((tf - 0.5) * DAY, (tf + 0.5) * DAY, 2001)
        k = int(np.argmin([dist(t) for t in ts]))
        t_ref = ts[k]                   # offset in seconds: the bounded search's tolerance scales with |x|
        m = minimize_scalar(lambda u: dist(t_ref + u), bounds=(-43.3, 43.3), method="bounded", options={"xatol": 1e-5})
        return m.fun - R_MOON_ENGINE, (t_ref + m.x) / DAY

    alt_nom, tf_nom = flyby_alt(te, ye)
    yg_post = np.concatenate([yg[:3], yg[3:] + dv])
    alt_rep, tf_rep = flyby_alt(tg, yg_post)

    def miss(dvt_mms):
        return flyby_alt(tg, np.concatenate([yg[:3], yg[3:] + dv + dvt_mms * 1e-6 * V]))[0] - alt_nom
    tweak = None
    try:
        a, b = -50.0, 50.0
        if miss(a) * miss(b) < 0:
            tweak = round(brentq(miss, a, b, xtol=1e-3), 3)
    except Exception:
        pass
    return {"gmat_minus_engine_at_departure": {
                "time_s": round((tg - te) * DAY, 4),
                "position_vnb_m": [round(float(dr @ e) * 1000, 2) for e in (V, N, Bv)],
                "velocity_vnb_mms": [round(float(dvv @ e) * 1e6, 3) for e in (V, N, Bv)]},
            "engine_flyby_alt_km": round(alt_nom, 3),
            "engine_replay_from_gmat_state_flyby_alt_km": round(alt_rep, 3),
            "gmat_flyby_alt_km": round(alt_gmat_km, 3),
            "share_of_miss_reproduced": (round((alt_rep - alt_nom) / (alt_gmat_km - alt_nom), 3)
                                         if abs(alt_gmat_km - alt_nom) > 1e-3 else None),
            "along_track_tweak_to_restore_flyby_mms": tweak}


def _parse_loop(report):
    rows = []
    for line in Path(report).read_text().splitlines():
        tok = line.split()
        if len(tok) < 5:
            continue
        rows.append((datetime.strptime(" ".join(tok[:4]), "%d %b %Y %H:%M:%S.%f"), [float(v) for v in tok[4:]]))
    return rows


def verify_loops(cases_file: str | Path, outdir: str | Path, window: str | None = None) -> dict:
    """GMAT check of every case in a loops_<year>.json (or a cases file with the same row format)."""
    d = json.loads(Path(cases_file).read_text())
    w = str(window or d["window"])
    sol = d.get("source_solution_full") or solutions()[w]
    results = {}
    for case in d["rows"]:
        if not case.get("feasible") or "depart_dv_eme2000_kms" not in case:
            continue
        name = f"{w}_{case['n_loops']}L_{case['launch_date']}"
        od = Path(outdir) / name
        od.mkdir(parents=True, exist_ok=True)
        script = write_loop_script(sol, case, od / f"{name}.script")
        try:
            report = run_script(script, od)
            res = check_loops(sol, case, report, report.parent / "loops.txt")
        except Exception as e:
            res = {"error": f"{type(e).__name__}: {e}", "passed": False}
        (od / "check.json").write_text(json.dumps(res, indent=2, default=str))
        results[name] = res
        print(f"{name}: {'PASS' if res.get('passed') else 'FAIL'} "
              + (f"failed {[k for k, v in res['gates'].items() if not v]} " if not res.get('passed') and 'gates' in res else "")
              + (f"perigee dt {res['loop_perigee_time_diff_s']:+.2f} s, dr {res['loop_perigee_radius_diff_km']:+.3f} km, "
                 f"dv(speed) {res['loop_perigee_speed_diff_mms']:+.1f} mm/s, "
                 f"departure dv {res['departure_dv_ms_gmat']:.2f} vs {res['departure_dv_ms_engine']:.2f} m/s, "
                 f"flyby alt {res['flyby_alt_gmat_km']:.2f} vs {res['flyby_alt_engine_km']:.2f} km, "
                 f"flyby dt {res['flyby_time_diff_s']:+.3f} s, correction {res['correction_ms']:.2f} m/s" if 'gates' in res else res.get("error", "")))
        if res.get("flyby_miss_explanation"):
            print(f"{name}: EXPLAIN {json.dumps(res['flyby_miss_explanation'])}")
    (Path(outdir) / "summary.json").write_text(json.dumps(results, indent=2, default=str))
    return results
