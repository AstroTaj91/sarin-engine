import numpy as np
from sarin_engine.core import lambert, muS, DAY

AU = 1.495978707e8


def test_quarter_circular_orbit():
    """A 90 degree transfer on a circular orbit must return the circular velocity."""
    R1 = np.array([[AU, 0.0, 0.0]])
    R2 = np.array([[0.0, AU, 0.0]])
    period = 2 * np.pi * np.sqrt(AU**3 / muS)
    V1, V2 = lambert(R1, R2, np.array([period / 4]))
    vc = np.sqrt(muS / AU)
    assert np.allclose(V1[0], [0.0, vc, 0.0], atol=1e-3)
    assert np.allclose(V2[0], [-vc, 0.0, 0.0], atol=1e-3)
