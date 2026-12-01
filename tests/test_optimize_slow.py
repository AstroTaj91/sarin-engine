"""Full-model reproduction of the published 2035 Sarin window (slow: several minutes).

Run with:  pytest -m slow                          (default ephemeris, JPL DE442 via SPICE)
           SARIN_EPHEMERIS=de421 pytest -m slow    (exact reproduction of the published paper)
"""
import pytest

from sarin_engine import ephem
from sarin_engine.gmat import solutions

pytestmark = pytest.mark.slow


def test_optimize_reproduces_published_2035(tmp_path):
    from sarin_engine.optimize import optimize
    r = optimize("2035", tmp_path, progress=lambda *_: None)
    pub = solutions()["2035"]
    assert r["trust_level"] == "T2", r["t2_checks"]
    # Published (paper, Table 2, DE421): flyby burn 3570.5 m/s, direct 3678.8 m/s, saving 108.3 m/s
    assert abs(r["moon"]["departure_dv_ms"] - pub["departure_dv_kms"] * 1000) < 1.0
    assert abs(r["saving_ms"] - 108.3) < 1.0
    if ephem.LEGACY:
        # Same ephemeris as the paper: the optimiser must land on the same trajectory.
        assert r["solution_for_gmat"]["flyby_epoch_tdb"][:13] == pub["flyby_epoch_tdb"][:13]
