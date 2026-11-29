"""Direct-launch baselines. Every campaign must first reproduce published direct-launch numbers."""
from __future__ import annotations

import json
from importlib import resources

import numpy as np
from astropy.time import Time

from .core import DAY, J0, lambert
from .eph421 import Eph421

_E = None


def _eph():
    global _E
    if _E is None:
        _E = Eph421()
    return _E


def min_direct_c3(center_date: str, half_width_days: int = 60, tof_min: float = 120, tof_max: float = 450,
                  vinf_arrival_max: float | None = None) -> dict:
    """Minimum launch C3 (km^2/s^2) for a zero-revolution Earth-Mars transfer near center_date (TDB, YYYY-MM-DD)."""
    E = _eph()
    t0 = (Time(center_date, scale="tdb") - J0).jd
    T = np.arange(t0 - half_width_days, t0 + half_width_days + 1, 1.0)
    F = np.arange(tof_min, tof_max + 1, 2.0)
    TT, FF = np.meshgrid(T, F, indexing="ij")
    pe, ve = E.earth(TT.ravel())
    pm, vm = E.mars((TT + FF).ravel())
    V1, V2 = lambert(pe, pm, FF.ravel() * DAY)
    c3 = ((V1 - ve) ** 2).sum(1)
    if vinf_arrival_max is not None:
        c3 = np.where(np.linalg.norm(V2 - vm, axis=1) <= vinf_arrival_max, c3, np.inf)
    k = int(np.argmin(c3))
    return {"min_c3": float(c3[k]), "launch_days_after_J0": float(TT.ravel()[k]), "tof_days": float(FF.ravel()[k])}


def handbook() -> dict:
    return json.loads(resources.files("sarin_engine").joinpath("data/handbook_mars.json").read_text())


# Approximate optimum direct-launch dates used to centre the search.
MARS_WINDOW_CENTERS = {"2035": "2035-06-23", "2037": "2037-09-08", "2039": "2039-09-26", "2041": "2041-10-21"}


def check_against_handbook(tol: float = 0.15) -> list[dict]:
    hb = handbook()["min_c3_km2s2"]
    rows = []
    for w, ref in hb.items():
        got = min_direct_c3(MARS_WINDOW_CENTERS[w])["min_c3"]
        rows.append({"window": w, "engine_c3": round(got, 3), "handbook_c3": ref, "diff": round(got - ref, 3),
                     "pass": abs(got - ref) <= tol})
    return rows
