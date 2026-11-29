from datetime import datetime

import numpy as np
from astropy.time import Time
from scipy.integrate import solve_ivp

from sarin_engine.core import J0, DAY, RM
from sarin_engine.fullmodel import Bodies
from sarin_engine.fb import geo_rhs_t
from sarin_engine import eph421
from sarin_engine.gmat import solutions


def test_2035_flyby_reproduces_from_stored_state():
    """Re-integrate the published 2035 post-burn state and recover the lunar periapsis."""
    sol = solutions()["2035"]
    tl = (Time(sol["tli_epoch_tdb"], scale="tdb") - J0).jd
    tf = (Time(sol["flyby_epoch_tdb"], scale="tdb") - J0).jd
    B = Bodies(tl - 1, tl + 4)
    s = solve_ivp(geo_rhs_t(B, tl), (0, 2.5 * DAY), np.array(sol["state_eme2000_km_kms"]), method="DOP853",
                  rtol=1e-11, atol=1e-6, dense_output=True, max_step=600)
    tt = np.linspace(0, 2.5 * DAY, 20001)
    r = s.sol(tt)[:3].T
    rm, _ = eph421.moon_geo(tl + tt / DAY)
    d = np.linalg.norm(r - rm, axis=1)
    k = int(np.argmin(d))
    assert abs((tl + tt[k] / DAY - tf) * 86400) < 30          # within the grid spacing
    assert abs(d[k] - RM - sol["flyby_altitude_km"]) < 2.0     # km
