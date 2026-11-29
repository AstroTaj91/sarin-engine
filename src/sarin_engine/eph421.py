import numpy as np, de421
from jplephem.ephem import Ephemeris
from astropy.time import Time
from . import core
_e=Ephemeris(de421); ES=_e.earth_share
J0JD=core.J0.jd; DAY=86400.0
def _pv(name,t):
    jd=J0JD+np.atleast_1d(np.asarray(t,float))
    p,v=_e.position_and_velocity(name,jd)
    return p.T, (v/DAY).T
def earth_bary(t):
    pb,vb=_pv('earthmoon',t); pm,vm=_pv('moon',t); return pb-ES*pm, vb-ES*vm
def sun_bary(t): return _pv('sun',t)
def earth_helio(t):
    pe,ve=earth_bary(t); ps,vs=sun_bary(t); return pe-ps, ve-vs
def mars_helio(t):
    pm,vm=_pv('mars',t); ps,vs=sun_bary(t); return pm-ps, vm-vs
def moon_geo(t): return _pv('moon',t)
def sun_geo(t):
    pe,ve=earth_bary(t); ps,vs=sun_bary(t); return ps-pe, vs-ve
class Eph421:
    def earth(self,t):
        t=np.asarray(t,float); p,v=earth_helio(t.ravel()); return p.reshape(t.shape+(3,)),v.reshape(t.shape+(3,))
    def mars(self,t):
        t=np.asarray(t,float); p,v=mars_helio(t.ravel()); return p.reshape(t.shape+(3,)),v.reshape(t.shape+(3,))
