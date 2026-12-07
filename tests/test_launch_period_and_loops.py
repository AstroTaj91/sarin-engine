import numpy as np
import pytest

from sarin_engine.core import dv_leo, muE, r0
from sarin_engine import window_width as ww
from sarin_engine import loops as L


def _npz(tmp_path):
    # direct: 5 launch days, best C3 9 on day 2; Moon: 3 flyby dates, coast 1 day
    D = np.arange(0.0, 2.5, 0.5)
    C3d = np.array([12.0, 10.0, 9.0, 10.0, 12.0])
    TF = np.array([1.0, 1.25, 1.5])
    C3L = np.array([-1.0, 0.0])
    best = np.array([[dv_leo(8.0), np.inf], [dv_leo(8.5), dv_leo(8.4)], [np.inf, np.inf]])
    tau = np.ones((3, 2))
    p = tmp_path / "w.npz"
    np.savez(p, TF=TF, C3L=C3L, best=best, tau=tau, D=D, C3d=C3d, C3d180=C3d)
    return p


def test_launch_period_counts_days(tmp_path):
    r = ww.launch_period(_npz(tmp_path), "2099", margins_ms=(0.0,))
    b = r["by_margin"][0]
    assert r["reference"]["direct_min_dv_ms"] == pytest.approx(dv_leo(9.0) * 1000, abs=0.1)
    assert b["direct_days"] == 0.5          # only the minimum day fits a budget of the minimum
    assert b["moon_days"] == 0.5            # two flyby dates fit, each 0.25-day bin
    assert r["reference"]["moon_min_launch_date"].startswith("2028-01-01")


def test_launch_period_monotone_in_margin(tmp_path):
    r = ww.launch_period(_npz(tmp_path), "2099", margins_ms=(0.0, 50.0, 500.0))
    d = [b["direct_days"] for b in r["by_margin"]]
    m = [b["moon_days"] for b in r["by_margin"]]
    assert d == sorted(d) and m == sorted(m)


def test_curves_bin_keeps_cheapest(tmp_path):
    c = ww.curves(_npz(tmp_path))
    i = int(np.argmin(c["moon_dv"]))
    assert c["moon_dv"][i] == pytest.approx(dv_leo(8.0))
    assert c["moon_flyby_day"][i] == 1.0


def test_kepler_period_round_trip():
    for P in (2.0, 7.5, 12.0):
        ra = L.apogee_for_period(r0, P)
        assert L.kepler_period_days(r0, ra) == pytest.approx(P, rel=1e-12)


def test_plan_uses_fewest_loops():
    sol = {"tli_epoch_tdb": "2035-06-25T08:01:37.401",
           "state_eme2000_km_kms": [r0, 0, 0, 0, np.sqrt(2 * muE / r0) * 0.99, 0]}
    plan, (Pmin, Pmax) = L.plan_dates(sol, (1, 2, 3), 1.0)
    assert Pmin < Pmax
    tN = L._days(sol["tli_epoch_tdb"])
    for n, tl in plan:
        lead = tN - tl
        assert Pmin - 1e-9 <= lead / n <= Pmax + 1e-9
        assert all(not (Pmin <= lead / m <= Pmax) for m in range(1, n))


def test_unpack_zero_is_kepler_speed_along_velocity():
    sol = {"tli_epoch_tdb": "2035-06-25T08:01:37.401",
           "state_eme2000_km_kms": [r0, 0, 0, 0, 10.9, 1.0]}
    tN = L._days(sol["tli_epoch_tdb"])
    pr = L.LoopProblem.__new__(L.LoopProblem)          # skip ephemeris set-up
    y = np.asarray(sol["state_eme2000_km_kms"], float)
    pr.rN, pr.vN, pr.N = y[:3], y[3:], 1
    pr.uv = pr.vN / np.linalg.norm(pr.vN); pr.ur = pr.rN / np.linalg.norm(pr.rN)
    pr.uh = np.cross(pr.ur, pr.uv); pr.uh /= np.linalg.norm(pr.uh)
    pr.vph0 = 10.5
    v, trims = pr._unpack(np.zeros(5))
    assert np.linalg.norm(v) == pytest.approx(10.5)
    assert np.allclose(v / 10.5, pr.uv)
    assert trims.shape == (1, 2) and not trims.any()


def test_vnb_burn_inverts():
    r = np.array([-3.0e5, 1.2e5, 4.0e4]); v = np.array([0.05, -0.28, 0.03])
    va = L.vnb_burn(r, v, -0.0054, -0.0028)
    assert np.allclose(L.pre_burn_velocity(r, va, -0.0054, -0.0028), v, atol=1e-13)


@pytest.mark.parametrize("cases_path", ["data/loops/loops_2035_cases.json", "data/compare/loops_2035_direct_cases.json"])
def test_loop_cases_close_forward(cases_path):
    """Fly every stored loop case FORWARD (launch state, VNB apogee trims in the pre-burn frame as GMAT
    applies them, departure burn) and check that it reaches the stored departure perigee: an independent
    check of the backward shooting, in the engine's own dynamics."""
    import json
    from pathlib import Path
    from scipy.integrate import solve_ivp
    from sarin_engine.core import DAY
    from sarin_engine.fullmodel import Bodies, geo_rhs
    from sarin_engine.gmat import solutions
    d = json.loads(Path(__file__).parents[1].joinpath(cases_path).read_text())
    sol = d.get("source_solution_full") or solutions()["2035"]
    target = np.asarray(sol["state_eme2000_km_kms"], float)
    tN = L._days(sol["tli_epoch_tdb"])
    for case in (r for r in d["rows"] if r["feasible"]):
        tL = L._days(case["launch_epoch_tdb"])
        B = Bodies(tL - 2, tN + 2); f = geo_rhs(B)
        y, t = np.asarray(case["launch_state_eme2000_km_kms"], float), tL
        for ta_iso, (tv, tn) in zip(case["apogee_epochs_tdb"], case["trims_forward_kms"]):
            ta = L._days(ta_iso)
            # atol 1e-9: on the 25-day, 450,000 km-apogee case the engine's default 1e-6 alone moves the
            # perigee by about 2 km (closure 3.3 km at 1e-6, 1.23 km at 1e-9 and 1e-13; see protocol 1b)
            y = solve_ivp(f, (t * DAY, ta * DAY), y, method="DOP853", rtol=1e-12, atol=1e-9).y[:, -1].copy()
            y[3:] = L.vnb_burn(y[:3], y[3:], tv, tn); t = ta
        y = solve_ivp(f, (t * DAY, tN * DAY), y, method="DOP853", rtol=1e-12, atol=1e-9).y[:, -1].copy()
        y[3:] += np.asarray(case["depart_dv_eme2000_kms"])
        assert np.linalg.norm(y[:3] - target[:3]) < 2.0, case["launch_date"]       # km
        assert np.linalg.norm(y[3:] - target[3:]) < 2e-3, case["launch_date"]      # km/s


def test_summarise_comparison_counts():
    from sarin_engine import compare as C
    direct_curve = [("2035-06-20", 3700.0), ("2035-06-22", 3680.0), ("2035-06-24", 3700.0)]
    loops = {"source_solution": {"departure_epoch_tdb": "2035-06-22T00:00:00"},
             "rows": [{"launch_date": "2035-06-18", "extra_dv_ms": 5.0, "feasible": True},
                      {"launch_date": "2035-06-17", "extra_dv_ms": 70.0, "feasible": True, "flag_investigate": True}]}
    flyby = [("2035-06-15", 3590.0), ("2035-06-16", 3580.0), ("2035-06-21", 3570.0)]
    r = C.summarise_comparison(direct_curve, 3680.0, [(3680.0, loops)], flyby, 3570.0)
    b1, b2 = r["by_budget"]["B1_flyby_opt_plus_50"], r["by_budget"]["B2_direct_opt"]
    assert b1["direct_no_loops"]["calendar_days"] == 0 and b1["direct_with_loops"]["dates"] == 0
    assert b1["flyby_with_loops"]["dates"] == 3 and b1["flyby_no_loops"]["dates"] == 1
    assert b2["direct_no_loops"]["days_interpolated"] == 0.0          # a single optimum point has zero width
    assert b2["direct_with_loops"]["dates"] == 1                       # the flagged 70 m/s row is not counted
    b3 = r["by_budget"]["B3_direct_opt_plus_50"]
    assert b3["direct_no_loops"]["days_interpolated"] == pytest.approx(4.0)
    assert b3["direct_with_loops"]["dates"] == 2
    assert b3["any_option_days"] == len(set(["2035-06-15", "2035-06-16", "2035-06-21", "2035-06-18", "2035-06-22"])
                                        | {"2035-06-20", "2035-06-21", "2035-06-22", "2035-06-23", "2035-06-24"})


def test_launch_window_bridges_one_gap_and_stops_over_budget():
    import sarin_engine.compare as C
    pts = [("2035-06-01", 120.0), ("2035-06-03", 90.0, "a"), ("2035-06-05", 80.0, "a"), ("2035-06-06", 70.0, "b"),
           ("2035-06-07", 60.0, "b"), ("2035-06-08", 95.0), ("2035-06-12", 50.0)]
    # 06-12 is the cheapest date but stands alone behind a 3-day gap: the widest window is 06-03..06-08
    w = C.launch_window(pts, 100.0)
    assert (w["earliest"], w["span_days"]) == ("2035-06-03", 6)
    w = C.launch_window(pts[:-1], 100.0)
    assert (w["earliest"], w["latest"], w["span_days"], w["sampled_days"]) == ("2035-06-03", "2035-06-08", 6, 5)
    assert w["bridged"] == ["2035-06-04"]
    assert C.launch_window(pts[:-1], 50.0)["span_days"] == 0
