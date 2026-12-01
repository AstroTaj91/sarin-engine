"""Planet, Moon and Sun positions for the Sarin Engine, read from JPL SPICE kernels.

Default (SARIN_EPHEMERIS unset or "de442"):
    JPL DE442, read from a SPICE SPK kernel. The package ships a slice of NAIF's de442.bsp covering
    2025-01-01 to 2051-01-01 TDB (data/kernels/de442_2025_2051.bsp). It was cut from the full file
    after its MD5 matched the value NAIF publishes (see data/kernels/de442_provenance.json and
    tools/make_kernels.py). Every stage uses it: the T1 survey, the T2 full model and, through
    SPICE mode, the T3 GMAT check.

SARIN_SPK=/path/to/any.bsp
    Use a different SPK kernel instead (for example NAIF's full de442.bsp, or de440s.bsp for a
    cross-check). It must contain the 14 standard DE segments.

SARIN_EPHEMERIS=de421 (legacy):
    Reproduce results published with engine v0.2.0 and the Sarin window paper exactly: JPL DE421
    from the `de421` package for T2/T3, and astropy's built-in analytic planet model for the T1
    survey.

Positions are in km and velocities in km/s, in the ICRF/J2000 equatorial frame. Time arguments
are days since J0 = 2028-01-01 00:00 TDB, as everywhere else in the engine.
"""
from __future__ import annotations

import os
from importlib import resources

import numpy as np

DAY = 86400.0
J0JD = 2461771.5  # 2028-01-01 00:00:00 TDB (core.J0)

NAME = os.environ.get("SARIN_EPHEMERIS", "de442").strip().lower()
LEGACY = NAME == "de421"

KERNEL_FILE = "de442_2025_2051.bsp"
CENTERS_FILE = "planet_centers_2025_2051.bsp"


def kernel_path() -> str:
    """Path of the planetary SPK kernel in use (None in legacy DE421 mode)."""
    if LEGACY:
        return None
    env = os.environ.get("SARIN_SPK")
    if env:
        return os.path.abspath(env)
    return str(resources.files("sarin_engine").joinpath("data/kernels/" + KERNEL_FILE))


def centers_path() -> str:
    """Small SPK that places planet centres (499, 599, ...) at their system barycentres (for GMAT)."""
    return str(resources.files("sarin_engine").joinpath("data/kernels/" + CENTERS_FILE))


if LEGACY:
    import de421
    from jplephem.ephem import Ephemeris

    _e = Ephemeris(de421)
    ES = _e.earth_share
    LABEL = "JPL DE421 (legacy mode)"

    def _pv(name, t):
        jd = J0JD + np.atleast_1d(np.asarray(t, float))
        p, v = _e.position_and_velocity(name, jd)
        return p.T, (v / DAY).T

    def earth_bary(t):
        pb, vb = _pv("earthmoon", t)
        pm, vm = _pv("moon", t)
        return pb - ES * pm, vb - ES * vm

else:
    import sys
    from jplephem.spk import SPK

    if sys.platform == "emscripten":  # browser (Pyodide): no memory maps, so read the 2.9 MB slice into RAM
        import io
        from jplephem.daf import DAF
        with open(kernel_path(), "rb") as _f:
            _k = SPK(DAF(io.BytesIO(_f.read())))
    else:
        _k = SPK.open(kernel_path())
    LABEL = "JPL DE442 (SPICE SPK)" if not os.environ.get("SARIN_SPK") else \
        "SPICE SPK " + os.path.basename(kernel_path())

    # DE421-package names used across the engine -> NAIF (centre, target) chains from the barycentre.
    _CHAINS = {
        "sun": [(0, 10)],
        "earthmoon": [(0, 3)],
        "earth": [(0, 3), (3, 399)],
        "mars": [(0, 4)],          # Mars system barycentre, as in DE421 before
        "venus": [(0, 2)],
        "jupiter": [(0, 5)],
        "saturn": [(0, 6)],
    }

    def _seg(c, t, jd):
        try:
            p, v = _k[c, t].compute_and_differentiate(jd)
        except ValueError as exc:  # jplephem raises OutOfRangeError (a ValueError) outside the slice
            raise ValueError(
                "Date outside the bundled DE442 slice (2025-2051). Set SARIN_SPK to NAIF's full "
                "de442.bsp to go further.") from exc
        return p.T, (v / DAY).T

    def _pv(name, t):
        jd = J0JD + np.atleast_1d(np.asarray(t, float))
        if name == "moon":  # geocentric Moon, matching the DE421 package convention
            pm, vm = _seg(3, 301, jd)
            pe, ve = _seg(3, 399, jd)
            return pm - pe, vm - ve
        P = V = 0.0
        for c, tgt in _CHAINS[name]:
            p, v = _seg(c, tgt, jd)
            P, V = P + p, V + v
        return P, V

    def earth_bary(t):
        return _pv("earth", t)


def sun_bary(t):
    return _pv("sun", t)


def earth_helio(t):
    pe, ve = earth_bary(t)
    ps, vs = sun_bary(t)
    return pe - ps, ve - vs


def mars_helio(t):
    pm, vm = _pv("mars", t)
    ps, vs = sun_bary(t)
    return pm - ps, vm - vs


def moon_geo(t):
    return _pv("moon", t)


def sun_geo(t):
    pe, ve = earth_bary(t)
    ps, vs = sun_bary(t)
    return ps - pe, vs - ve


class Ephem:
    """Heliocentric Earth and Mars, vectorised over any array of times (days since J0)."""

    def earth(self, t):
        t = np.asarray(t, float)
        p, v = earth_helio(t.ravel())
        return p.reshape(t.shape + (3,)), v.reshape(t.shape + (3,))

    def mars(self, t):
        t = np.asarray(t, float)
        p, v = mars_helio(t.ravel())
        return p.reshape(t.shape + (3,)), v.reshape(t.shape + (3,))


def gmat_solar_system() -> str:
    """SolarSystem lines for generated GMAT scripts, so the T3 check flies through the same planet
    positions as the engine. SPICE mode models planet centres, so Mars and the outer planets also
    get the small planet-centre kernel (see tools/make_kernels.py)."""
    if LEGACY:
        return "SolarSystem.EphemerisSource = 'DE421';"
    k = kernel_path().replace("\\", "/")
    c = centers_path().replace("\\", "/")
    lines = ["SolarSystem.EphemerisSource = 'SPICE';", f"SolarSystem.SPKFilename = '{k}';"]
    for body in ("Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
        lines.append(f"{body}.OrbitSpiceKernelName = {{'{c}'}};")
    return "\n".join(lines)


def describe() -> dict:
    """Machine-readable description for provenance manifests."""
    d = {"ephemeris": LABEL, "mode": "legacy-de421" if LEGACY else "spice"}
    if not LEGACY:
        import hashlib
        d["spk_file"] = os.path.basename(kernel_path())
        d["spk_sha256"] = hashlib.sha256(open(kernel_path(), "rb").read()).hexdigest()
    return d
