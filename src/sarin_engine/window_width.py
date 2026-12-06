"""Launch period ("window width"): how many launch days a given rocket can use.

    sarin window-width 2035

A window's best departure burn says nothing about how many days a rocket can actually launch on.
This module turns the T1 survey grid into a launch-period measure, for the best direct launch and
for the best single lunar flyby, on the same footing:

1. For every launch date, the cheapest departure burn from the 200 km parking orbit.
   Direct: one burn on the launch date (survey grid, every 0.5 day).
   Moon flyby: the flyby date and launch energy are swept by the survey; the launch date is the
   flyby date minus the parking-orbit-to-Moon coast time, so each flyby date maps to one launch
   date per launch energy. Launch dates are binned to BIN_DAYS and the cheapest burn per bin kept.
2. A rocket is described by its burn budget, stated relative to the best direct launch of the
   window: budget = direct minimum + margin. The launch period at that budget is the total length
   of launch dates whose burn fits, in days, plus the list of contiguous intervals.

Every number comes from the saved survey grid (trust level T1). It is a lead, not a result: the
full model (T2) and GMAT (T3) can move a burn by tens of m/s. Phasing loops (`sarin loops`) add to
this measure by letting a launch happen whole revolutions before the departure from perigee.
"""
from __future__ import annotations

import json
import os
import warnings
from pathlib import Path

import numpy as np

from .core import DAY, J0, dv_leo  # noqa: F401  (DAY kept for callers)

BIN_DAYS = 0.25
DEFAULT_MARGINS_MS = (0.0, 25.0, 50.0, 100.0)


def _iso(t_days: float) -> str:
    import astropy.units as u
    return (J0 + float(t_days) * u.day).tdb.isot[:10]


def _intervals(days: np.ndarray, ok: np.ndarray, step: float) -> list[list[float]]:
    """Contiguous runs of True in ok, as [start, end] launch days (end inclusive of its bin)."""
    out, start = [], None
    for d, k in zip(days, ok):
        if k and start is None:
            start = d
        if not k and start is not None:
            out.append([float(start), float(prev + step)])
            start = None
        prev = d
    if start is not None:
        out.append([float(start), float(days[-1] + step)])
    return out


def curves(npz: str | Path) -> dict:
    """Cheapest departure burn (km/s) per launch date for direct and Moon-flyby launches."""
    r = np.load(npz)
    TF, best, tau, C3L = r["TF"], r["best"], r["tau"], r["C3L"]
    D, C3d = r["D"], r["C3d"]
    dv_direct = np.where(np.isfinite(C3d), dv_leo(np.where(np.isfinite(C3d), C3d, 0.0)), np.inf)

    launch = TF[:, None] - tau                       # launch date for every (flyby date, launch energy)
    ok = np.isfinite(best) & np.isfinite(launch)
    lo = np.floor(np.nanmin(np.where(ok, launch, np.nan)) / BIN_DAYS) * BIN_DAYS
    hi = np.ceil(np.nanmax(np.where(ok, launch, np.nan)) / BIN_DAYS) * BIN_DAYS
    bins = np.arange(lo, hi + BIN_DAYS / 2, BIN_DAYS)
    dv_moon = np.full(len(bins), np.inf)
    idx = np.floor((launch[ok] - lo) / BIN_DAYS + 1e-9).astype(int)
    np.minimum.at(dv_moon, idx, best[ok])
    # remember which flyby date gave each bin's minimum (for reporting)
    flyby_of_bin = np.full(len(bins), np.nan)
    it, _k = np.nonzero(ok)
    order = np.lexsort((best[ok], idx))                # by bin, then cheapest first
    first = np.ones(len(order), bool)
    first[1:] = idx[order][1:] != idx[order][:-1]
    flyby_of_bin[idx[order][first]] = TF[it[order][first]]
    return {"direct_days": D, "direct_dv": dv_direct, "moon_days": bins, "moon_dv": dv_moon,
            "moon_flyby_day": flyby_of_bin, "C3L": C3L}


def _interp_width(days: np.ndarray, dv: np.ndarray, budget: float) -> float:
    """Length of launch dates under the budget, with linear interpolation between grid points
    (counting points x step overstates a single-point minimum by up to one step)."""
    d, v = np.asarray(days, float), np.where(np.isfinite(dv), dv, 1e9)
    w = 0.0
    for a, b, va, vb in zip(d[:-1], d[1:], v[:-1], v[1:]):
        if va <= budget and vb <= budget:
            w += b - a
        elif (va <= budget) != (vb <= budget) and abs(vb - va) < 1e8:
            w += (b - a) * ((budget - min(va, vb)) / abs(vb - va))
    return w


def launch_period(npz: str | Path, window: str, margins_ms=DEFAULT_MARGINS_MS) -> dict:
    c = curves(npz)
    ref = float(np.min(c["direct_dv"]))
    d_step = float(np.median(np.diff(c["direct_days"])))
    out = {
        "window": str(window),
        "trust_level": "T1",
        "reference": {
            "definition": "budget = best direct-launch departure burn of the window + margin",
            "direct_min_dv_ms": round(ref * 1000, 1),
            "direct_min_launch_date": _iso(c["direct_days"][int(np.argmin(c["direct_dv"]))]),
            "moon_min_dv_ms": round(float(np.min(c["moon_dv"])) * 1000, 1),
            "moon_min_launch_date": _iso(c["moon_days"][int(np.argmin(c["moon_dv"]))]),
        },
        "grid": {"direct_step_days": d_step, "moon_bin_days": BIN_DAYS},
        "limits": [
            "Moon-flyby burns include any burn the survey allows at the flyby (powered flyby), counted in the budget.",
            "The survey's launch-energy step (1 km2/s2, about 45 m/s of departure burn) is coarser than the 25 m/s "
            "margin steps, so Moon-day differences between neighbouring margins are not resolved.",
            "Day counts are grid points x step (bias up to one step); *_interpolated gives the interpolated length.",
        ],
        "by_margin": [],
        "own_minimum_plus_50": {},
    }
    for m in margins_ms:
        budget = ref + m / 1000.0
        okd = c["direct_dv"] <= budget
        okm = c["moon_dv"] <= budget
        out["by_margin"].append({
            "margin_ms": m,
            "budget_dv_ms": round(budget * 1000, 1),
            "direct_days": round(float(okd.sum() * d_step), 2),
            "moon_days": round(float(okm.sum() * BIN_DAYS), 2),
            "direct_days_interpolated": round(_interp_width(c["direct_days"], c["direct_dv"], budget), 2),
            "moon_days_interpolated": round(_interp_width(c["moon_days"], c["moon_dv"], budget), 2),
            "direct_intervals": [[_iso(a), _iso(b)] for a, b in _intervals(c["direct_days"], okd, d_step)],
            "moon_intervals": [[_iso(a), _iso(b)] for a, b in _intervals(c["moon_days"], okm, BIN_DAYS)],
        })
    for fam, days_key, dv_key, step in (("direct", "direct_days", "direct_dv", d_step),
                                        ("moon", "moon_days", "moon_dv", BIN_DAYS)):
        ok = c[dv_key] <= np.min(c[dv_key]) + 0.050
        out["own_minimum_plus_50"][fam] = round(float(ok.sum() * step), 2)
    return out


def write_curves_csv(npz: str | Path, path: str | Path) -> Path:
    c = curves(npz)
    path = Path(path)
    with open(path, "w") as f:
        f.write("family,launch_date,launch_days_after_J0,dv_ms,flyby_date\n")
        for d, v in zip(c["direct_days"], c["direct_dv"]):
            if np.isfinite(v):
                f.write(f"direct,{_iso(d)},{d:.2f},{v*1000:.1f},\n")
        for d, v, fb in zip(c["moon_days"], c["moon_dv"], c["moon_flyby_day"]):
            if np.isfinite(v):
                f.write(f"moon,{_iso(d)},{d:.2f},{v*1000:.1f},{_iso(fb)}\n")
    return path


def run(window: str, outdir: str | Path = "runs", margins_ms=DEFAULT_MARGINS_MS, progress=print) -> dict:
    from .optimize import _survey_file
    from .provenance import write_manifest
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        npz = _survey_file(str(window), out, progress)
        res = launch_period(npz, window, margins_ms)
        csv = write_curves_csv(npz, out / f"launch_period_{window}.csv")
    f = out / f"launch_period_{window}.json"
    f.write_text(json.dumps(res, indent=2))
    write_manifest(out / f"launch_period_{window}.manifest.json", command="window-width",
                   args={"window": str(window), "margins_ms": list(margins_ms)}, outputs=[f, csv, npz])
    return res


def summarise(r: dict) -> str:
    ref = r["reference"]
    lines = [f"Mars window {r['window']}: launch period (trust level {r['trust_level']}, a lead, not a result)",
             f"  Best direct launch {ref['direct_min_launch_date']}: {ref['direct_min_dv_ms']:.0f} m/s. "
             f"Best Moon flyby launch {ref['moon_min_launch_date']}: {ref['moon_min_dv_ms']:.0f} m/s.",
             "  Rocket budget (direct minimum + margin)   direct days   Moon-flyby days"]
    for b in r["by_margin"]:
        lines.append(f"    +{b['margin_ms']:>5.0f} m/s ({b['budget_dv_ms']:.0f} m/s)          "
                     f"{b['direct_days']:>8.2f}      {b['moon_days']:>8.2f}")
    o = r["own_minimum_plus_50"]
    lines.append(f"  Days within 50 m/s of each family's own minimum: direct {o['direct']:.2f}, Moon flyby {o['moon']:.2f}")
    return "\n".join(lines)
