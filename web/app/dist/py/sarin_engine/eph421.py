"""Backwards-compatible alias. The ephemeris now lives in ephem.py: JPL DE442 read from a SPICE
kernel by default, or DE421 when SARIN_EPHEMERIS=de421."""
from .ephem import *  # noqa: F401,F403
from .ephem import _pv, Ephem as Eph421  # noqa: F401
