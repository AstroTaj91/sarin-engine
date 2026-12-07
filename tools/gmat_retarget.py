"""Re-aim a Moon-route loop case's departure burn from GMAT's own departure state (docs/protocols/gmat_moon_route_gate_miss.md).

Takes the EXPLAIN line printed by `sarin loops <window> --gmat` (GMAT-minus-engine time, position and velocity at
the departure perigee, in the engine's VNB frame), rebuilds GMAT's state, and solves for the change to the burn
(along-track V and in-plane B) that restores the engine's flyby altitude and time in the engine's model. Writes a
case file whose departure burn is the re-aimed one, for GMAT to fly.

    python tools/gmat_retarget.py --window 2039 --cases data/phase1d/gmat_cases_flyby_2039.json \
        --date 2039-09-13 --n 2 --explain '<json from the EXPLAIN line>' --out data/phase1d/gmat_cases_flyby_2039_retargeted.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sarin_engine import gmat                      # noqa: E402
from sarin_engine.core import DAY                   # noqa: E402
from sarin_engine.fullmodel import Bodies, geo_rhs  # noqa: E402
from sarin_engine.loops import _days                # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--window", required=True); p.add_argument("--cases", required=True)
p.add_argument("--date", required=True); p.add_argument("--n", type=int, required=True)
p.add_argument("--explain", required=True); p.add_argument("--out", required=True)
a = p.parse_args()
sol = gmat.solutions()[a.window]
ex = json.loads(a.explain)["gmat_minus_engine_at_departure"]
case = dict(next(r for r in json.load(open(a.cases))["rows"] if r["launch_date"] == a.date and r["n_loops"] == a.n))
ye = np.array(sol["state_eme2000_km_kms"]); te = _days(sol["tli_epoch_tdb"]); tf = _days(sol["flyby_epoch_tdb"])
B = Bodies(te - 1, tf + 2); f = geo_rhs(B)


def flyby(t0, y0):
    s = solve_ivp(f, (t0 * DAY, (tf + 1) * DAY), y0, method="DOP853", rtol=1e-12, atol=1e-9, dense_output=True)
    d = lambda t: np.linalg.norm(s.sol(t)[:3] - B.m(t / DAY))
    ts = np.linspace((tf - .5) * DAY, (tf + .5) * DAY, 2001); k = int(np.argmin([d(t) for t in ts]))
    t_ref = ts[k]                       # search an offset in seconds: the bounded search's tolerance scales with |x|
    m = minimize_scalar(lambda u: d(t_ref + u), bounds=(-43.3, 43.3), method="bounded", options={"xatol": 1e-5})
    return np.array([m.fun - gmat.R_MOON_ENGINE, (t_ref - tf * DAY) + m.x])


def vnb(r, v):
    V = v / np.linalg.norm(v); N = np.cross(r, v); N /= np.linalg.norm(N); return V, N, np.cross(V, N)


dv = np.array(case["depart_dv_eme2000_kms"]); re_, ve = ye[:3], ye[3:] - dv
V, N, Bv = vnb(re_, ve)
rg = re_ + np.array(ex["position_vnb_m"]) @ np.array([V, N, Bv]) / 1000.0
vg = ve + np.array(ex["velocity_vnb_mms"]) @ np.array([V, N, Bv]) * 1e-6
tg = te + ex["time_s"] / DAY
Vg, Ng, Bg = vnb(rg, vg)
goal = flyby(te, ye)
F = lambda x: flyby(tg, np.concatenate([rg, vg + dv + (x[0] * Vg + x[1] * Bg) * 1e-3]))
x = np.zeros(2); miss0 = F(x) - goal
for _ in range(8):
    J = np.column_stack([(F(x + h) - F(x)) / 1e-3 for h in (np.array([1e-3, 0.]), np.array([0., 1e-3]))])
    x = x - np.linalg.solve(J, F(x) - goal)
    res = F(x) - goal
    if abs(res[0]) < 1e-3 and abs(res[1]) < 1e-3:
        break
case["depart_dv_eme2000_kms"] = list(dv + (x[0] * Vg + x[1] * Bg) * 1e-3)
case["retarget"] = {"miss_before_alt_km": round(float(miss0[0]), 3), "miss_before_time_s": round(float(miss0[1]), 3),
                    "retarget_dv_mps_V_B": [round(float(x[0]), 4), round(float(x[1]), 4)],
                    "retarget_dv_mps": round(float(np.hypot(*x)), 4),
                    "after_alt_km": round(float(res[0]), 5), "after_time_s": round(float(res[1]), 5)}
Path(a.out).write_text(json.dumps({"window": a.window, "note": "Moon-route loop case with the departure burn re-aimed from GMAT's own state",
                                   "source_solution": "stored Sarin window solution", "rows": [case]}, indent=1))
print(json.dumps(case["retarget"]))
