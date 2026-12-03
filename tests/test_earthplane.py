"""Plane-change module: analytic baselines against textbook values, saved results against their gates."""
import json
from pathlib import Path

import numpy as np
import pytest

from sarin_engine import earthplane as ep
from sarin_engine.earthplane_gmat import insertion_from_state

DATA = Path(__file__).resolve().parents[1] / "data" / "earthplane"


def test_hohmann_no_plane_change_matches_textbook():
    # LEO 300 km -> GEO, coplanar Hohmann: 2.43 + 1.46 = 3.89 km/s (standard textbook example)
    h = ep.hohmann_plane_change(ep.RE + 300.0, ep.R_GEO, 0.0)
    assert 3.88 < h["total"] < 3.90


def test_hohmann_from_cape_is_about_4_27():
    h = ep.hohmann_plane_change(ep.RE + 185.0, ep.R_GEO, 28.5)
    assert 4.25 < h["total"] < 4.29
    assert h["total"] <= h["all_at_apogee"]


def test_biparabolic_limit():
    b = ep.bielliptic_plane_change(ep.RE + 167.0, ep.R_GEO, 180.0)
    v1, v2 = np.sqrt(ep.muE / (ep.RE + 167.0)), np.sqrt(ep.muE / ep.R_GEO)
    assert b["biparabolic"] == pytest.approx((np.sqrt(2) - 1) * (v1 + v2))
    assert b["total"] > b["biparabolic"]


def test_insertion_from_state_zero_for_circular_equatorial():
    r = [ep.R_GEO, 0.0, 0.0]
    v = [0.0, np.sqrt(ep.muE / ep.R_GEO), 0.0]
    assert insertion_from_state(r, v, 0.0) == pytest.approx(0.0, abs=1e-9)
    assert insertion_from_state(r, [-a for a in v], 180.0) == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("f", [DATA / f"{c}.json" for c in ep.CASES], ids=lambda p: p.stem)
def test_saved_cases_meet_their_constraints(f):
    d = json.loads(f.read_text())
    assert abs(d["perigee_radius_km"] - ep.R_GEO) < 0.01
    assert abs(d["final_inc_deg"] - d["target_inc_deg"]) < 0.01
    assert d["perilune_alt_km"] >= ep.MIN_PERILUNE_ALT - 1e-3
    assert d["dv_total_ms"] == pytest.approx(d["dv_tli_ms"] + d["dv_insertion_ms"])
