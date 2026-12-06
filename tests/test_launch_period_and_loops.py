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
    v, trims = pr._unpack(np.zeros(4))
    assert np.linalg.norm(v) == pytest.approx(10.5)
    assert np.allclose(v / 10.5, pr.uv)
    assert trims.shape == (1,) and trims[0] == 0
