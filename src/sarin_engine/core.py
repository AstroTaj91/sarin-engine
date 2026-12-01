import numpy as np
from astropy.time import Time
from astropy.coordinates import get_body_barycentric_posvel, solar_system_ephemeris
import astropy.units as u
muS=1.32712440018e11; muE=398600.4418; muM=4902.800; muMa=42828.37
RE=6378.137; RM=1737.4; RMa=3389.5; r0=RE+200.0; vc=np.sqrt(muE/r0)
EPS=np.radians(23.4392911); ECL_N=np.array([0,-np.sin(EPS),np.cos(EPS)])
DAY=86400.0
J0=Time('2028-01-01T00:00:00',scale='tdb')
from . import ephem as _ephem
def _pv(body,jd):
    """Barycentric position (km) and velocity (km/s) of sun/earth/mars/moon at TDB Julian dates.
    JPL DE442 via SPICE by default; astropy's built-in analytic model in legacy mode
    (SARIN_EPHEMERIS=de421), which is what the published T1 survey grids used."""
    if not _ephem.LEGACY:
        t=np.asarray(jd,float)-_ephem.J0JD
        if body=='moon':
            pe,ve=_ephem.earth_bary(t); pm,vm=_ephem.moon_geo(t)
            return pe+pm, ve+vm
        return _ephem._pv(body,t)
    t=Time(jd,format='jd',scale='tdb')
    with solar_system_ephemeris.set('builtin'):
        p,v=get_body_barycentric_posvel(body,t)
    return p.xyz.to(u.km).value.T, v.xyz.to(u.km/u.s).value.T
class Eph:
    """heliocentric Earth/Mars daily (t in days since J0), cubic Hermite interp"""
    def __init__(self,d0=0,d1=3000,step=0.5):
        self.t=np.arange(d0,d1+step,step); jd=J0.jd+self.t
        ps,vs=_pv('sun',jd); pe,ve=_pv('earth',jd); pm,vm=_pv('mars',jd)
        self.E=(pe-ps,ve-vs); self.M=(pm-ps,vm-vs); self.step=step
    def _h(self,X,V,t):
        t=np.asarray(t,float); i=np.clip(((t-self.t[0])/self.step).astype(int),0,len(self.t)-2)
        h=self.step*DAY; s=((t-self.t[i])/self.step)[...,None]
        p0,p1,v0,v1=X[i],X[i+1],V[i]*h,V[i+1]*h
        h00=2*s**3-3*s**2+1;h10=s**3-2*s**2+s;h01=-2*s**3+3*s**2;h11=s**3-s**2
        pos=h00*p0+h10*v0+h01*p1+h11*v1
        d00=6*s**2-6*s;d10=3*s**2-4*s+1;d01=-6*s**2+6*s;d11=3*s**2-2*s
        vel=(d00*p0+d10*v0+d01*p1+d11*v1)/h
        return pos,vel
    def earth(self,t): return self._h(*self.E,t)
    def mars(self,t): return self._h(*self.M,t)
def moon_geo(t):
    jd=J0.jd+np.asarray(t,float)
    pm,vm=_pv('moon',jd); pe,ve=_pv('earth',jd)
    return pm-pe, vm-ve
def stumpff(z):
    C=np.empty_like(z);S=np.empty_like(z)
    p=z>1e-6;n=z<-1e-6;o=~(p|n)
    sz=np.sqrt(z[p]);C[p]=(1-np.cos(sz))/z[p];S[p]=(sz-np.sin(sz))/sz**3
    sn=np.sqrt(-z[n]);C[n]=(np.cosh(sn)-1)/(-z[n]);S[n]=(np.sinh(sn)-sn)/sn**3
    C[o]=0.5-z[o]/24;S[o]=1/6-z[o]/120
    return C,S
def lambert(R1,R2,tof,mu=muS,it=90):
    """vectorized 0-rev prograde (w.r.t. ecliptic) Lambert. R1,R2 (...,3), tof s"""
    r1=np.linalg.norm(R1,axis=-1);r2=np.linalg.norm(R2,axis=-1)
    c=np.clip((R1*R2).sum(-1)/(r1*r2),-1,1)
    cr=np.cross(R1,R2)@ECL_N
    dnu=np.where(cr>=0,np.arccos(c),2*np.pi-np.arccos(c))
    A=np.sin(dnu)*np.sqrt(r1*r2/(1-np.cos(dnu)))
    lo=np.full(r1.shape,-4*np.pi**2+1e-6);hi=np.full(r1.shape,4*np.pi**2-1e-6)
    tof=np.broadcast_to(tof,r1.shape)
    for _ in range(it):
        z=0.5*(lo+hi);C,S=stumpff(z)
        y=r1+r2+A*(z*S-1)/np.sqrt(C)
        yp=np.maximum(y,1e-12)
        F=(yp/C)**1.5*S+A*np.sqrt(yp)-np.sqrt(mu)*tof
        F=np.where(y<0,-1e30,F)
        g=F>0;hi=np.where(g,z,hi);lo=np.where(g,lo,z)
    z=0.5*(lo+hi);C,S=stumpff(z);y=r1+r2+A*(z*S-1)/np.sqrt(C)
    f=1-y/r1;gg=A*np.sqrt(np.maximum(y,0)/mu);gd=1-y/r2
    V1=(R2-f[...,None]*R1)/gg[...,None];V2=(gd[...,None]*R2-R1)/gg[...,None]
    return V1,V2
def dv_leo(C3): return np.sqrt(C3+2*muE/r0)-vc
def date(t): return (J0+t*u.day).iso[:10]
