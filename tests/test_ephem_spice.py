"""The engine's planet positions come from JPL's DE442 SPICE kernel, and match NAIF's own toolkit."""
import hashlib
import json
from importlib import resources

import numpy as np
import pytest

from sarin_engine import ephem

KDIR = resources.files("sarin_engine").joinpath("data/kernels")


def test_default_is_de442_spice():
    assert not ephem.LEGACY
    assert ephem.LABEL.startswith("JPL DE442")


def test_bundled_kernels_match_provenance_record():
    prov = json.loads(KDIR.joinpath("de442_provenance.json").read_text())
    assert prov["source_md5"] == "446656322267e7b819a26cb08a0d8718"  # NAIF aa_checksums.txt for de442.bsp
    for f, key in [(prov["slice_file"], "slice_sha256"), (prov["planet_centers_file"], "planet_centers_sha256")]:
        assert hashlib.sha256(KDIR.joinpath(f).read_bytes()).hexdigest() == prov[key], f


def test_engine_matches_naif_cspice():
    """Independent reader: NAIF's CSPICE toolkit (via spiceypy) on the same kernel."""
    sp = pytest.importorskip("spiceypy")
    sp.kclear()
    sp.furnsh(ephem.kernel_path())
    t = np.linspace(-400, 6900, 200)  # 2026 to 2046
    et = (ephem.J0JD + t - 2451545.0) * 86400.0
    ref = lambda tgt, obs: np.array([sp.spkgeo(tgt, e, "J2000", obs)[0] for e in et])
    for (p, v), r in [(ephem.earth_helio(t), ref(399, 10)), (ephem.mars_helio(t), ref(4, 10)),
                      (ephem.moon_geo(t), ref(301, 399))]:
        assert np.abs(p - r[:, :3]).max() < 1e-6      # km (1 mm)
        assert np.abs(v - r[:, 3:]).max() < 1e-9      # km/s
    sp.kclear()


def test_de442_close_to_de421():
    """DE442 and DE421 agree to about a kilometre for Mars over 2026-2046: the upgrade cannot move results much."""
    import de421
    from jplephem.ephem import Ephemeris
    e = Ephemeris(de421)
    t = np.linspace(-400, 6900, 200)
    jd = ephem.J0JD + t
    pos = lambda n: e.position(n, jd).T
    mars421 = pos("mars") - pos("sun")
    d = np.linalg.norm(ephem.mars_helio(t)[0] - mars421, axis=1).max()
    assert 0.0 < d < 3.0, d


def test_gmat_scripts_use_the_same_kernel(tmp_path):
    from sarin_engine import gmat
    text = gmat.write_script(gmat.solutions()["2035"], tmp_path / "t.script").read_text()
    assert "SolarSystem.EphemerisSource = 'SPICE';" in text
    assert "de442_2025_2051.bsp" in text and "planet_centers_2025_2051.bsp" in text


def test_outside_slice_gives_clear_error():
    with pytest.raises(ValueError, match="2025-2051"):
        ephem.mars_helio(np.array([9000.0]))  # 2052
