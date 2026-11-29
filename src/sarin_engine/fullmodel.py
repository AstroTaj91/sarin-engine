import numpy as np, json, warnings; warnings.filterwarnings('ignore')
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize
from .core import *
from . import eph421
from .lunar import vel_for_asym, tof_from_perigee
from .eph421 import Eph421
E=Eph421(); RPF=RM+100.0
TOFG=np.arange(90,451,3.0)
class Bodies:
    def __init__(self,t0,t1,dt=1/48):
        ts=np.arange(t0,t1+dt,dt)
        pm,_=eph421.moon_geo(ts); ps,_=eph421.sun_geo(ts)
        self.m=CubicSpline(ts,pm); self.s=CubicSpline(ts,ps)
def geo_rhs(B):
    def f(t,y):
        td=t/DAY; r=y[:3]; rm=B.m(td); rs=B.s(td)
        dm=rm-r; ds=rs-r
        a=-muE*r/np.linalg.norm(r)**3+muM*(dm/np.linalg.norm(dm)**3-rm/np.linalg.norm(rm)**3)+muS*(ds/np.linalg.norm(ds)**3-rs/np.linalg.norm(rs)**3)
        return np.concatenate([y[3:],a])
    return f
def patched_init(npz,PSI=np.radians(np.arange(0,360,1.0))):
    """rebuild best patched-conic lunar solution from search grid file; returns LEO state, t0, tf, tof"""
    r=np.load(npz); TF,best,tau,C3L=r['TF'],r['best'],r['tau'],r['C3L']
    it,k=np.unravel_index(np.nanargmin(best),best.shape); tf=TF[it]; c3=C3L[k]
    return refine_patched(tf,c3,PSI)
def refine_patched(tf,c3,PSI=np.radians(np.arange(0,360,1.0))):
    rM,vM=eph421.moon_geo(tf); rM,vM=rM[0],vM[0]; rn=np.linalg.norm(rM); rh=rM/rn
    te=tf+3.0; pe,ve=E.earth(np.full(len(TOFG),te)); pm,vm=E.mars(te+TOFG)
    V1,V2=lambert(pe,pm,TOFG*DAY); Vreq=V1-ve; arr=np.linalg.norm(V2-vm,axis=1)
    vel,val,rp=vel_for_asym(rM,Vreq); val&=(arr<=5.65)[:,None]
    vp=np.sqrt(c3+2*muE/r0); vtot=np.sqrt(c3+2*muE/rn); vt=r0*vp/rn; vr=np.sqrt(vtot**2-vt**2)
    e1=np.cross(rh,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(rh,e1)
    best=(np.inf,)
    for p in PSI:
        td=np.cos(p)*e1+np.sin(p)*e2; win=vr*rh+vt*td-vM; vi=np.linalg.norm(win)
        w=vel-vM; vo=np.linalg.norm(w,axis=-1)
        al=np.arccos(np.clip((w@win)/(vo*vi),-1,1))
        dc=np.arcsin(1/(1+RPF*vi**2/muM))+np.arcsin(1/(1+RPF*vo**2/muM))
        c=np.abs(np.sqrt(vo**2+2*muM/RPF)-np.sqrt(vi**2+2*muM/RPF))+np.where(al>dc,2*vo*np.sin((al-dc)/2),0)
        c=np.where(val,c,np.inf); m,b=np.unravel_index(np.argmin(c),c.shape)
        if c[m,b]<best[0]: best=(c[m,b],p,m,b)
    cost,p,m,b=best
    td=np.cos(p)*e1+np.sin(p)*e2
    e=r0*vp**2/muE-1; pp=r0*(1+e); nu=np.arccos(np.clip((pp/rn-1)/e,-1,1))
    ph=np.cos(nu)*rh-np.sin(nu)*td; qh=np.sin(nu)*rh+np.cos(nu)*td
    tau=tof_from_perigee(np.array([c3]),rn)[0]/DAY
    return dict(t0=tf-tau,tf=tf,r=r0*ph,v=vp*qh,tof=float(TOFG[m]),ta=te+float(TOFG[m]),flyby_cost=float(cost),c3=float(c3))
def helio_rhs(Bh):
    def f(t,y):
        td=t/DAY; r=y[:3]; a=-muS*r/np.linalg.norm(r)**3
        for P,mu in ((Bh.e,muE+muM),(Bh.ma,muMa)):
            d=P(td)-r; a=a+mu*d/np.linalg.norm(d)**3
        return np.concatenate([y[3:],a])
    return f
class HelioB:
    def __init__(self,t0,t1,dt=0.5):
        ts=np.arange(t0,t1+dt,dt)
        pb,_=eph421._pv('earthmoon',ts); ps,_=eph421.sun_bary(ts); pmr,_=eph421._pv('mars',ts)
        self.e=CubicSpline(ts,pb-ps); self.ma=CubicSpline(ts,pmr-ps)
def evaluate(t0,r,v,ta,B,Bh,t_exit_days=5.0,t_helio_days=40.0,moon=True,detail=False):
    """integrate geo phase then helio phase; return correction dv needed to reach Mars at ta, plus diagnostics"""
    y0=np.concatenate([r,v])
    ev=lambda t,y: np.linalg.norm(y[:3]-B.m(t0+t/DAY))-RM; ev.terminal=True
    s=solve_ivp(geo_rhs(B),(0,t_exit_days*DAY),y0,method='DOP853',rtol=1e-11,atol=1e-4,events=ev,dense_output=detail)
    if s.status==1: return np.inf,None
    yg=s.y[:,-1]; te=t0+t_exit_days
    # moon closest approach
    info={}
    if detail:
        tt=np.linspace(0,t_exit_days*DAY,40000); Y=s.sol(tt); dm=np.linalg.norm(Y[:3].T-B.m(t0+tt/DAY),axis=1)
        i=np.argmin(dm); info.update(flyby_alt=dm[i]-RM,flyby_t=t0+tt[i]/DAY)
        yy=s.sol(tt[-1]); info['C3_exit']=float(np.dot(yg[3:],yg[3:])-2*muE/np.linalg.norm(yg[:3]))
    pe,ve=E.earth(np.array([te])); yh=np.concatenate([yg[:3]+pe[0],yg[3:]+ve[0]])
    sh=solve_ivp(helio_rhs(Bh),(te*DAY,(te+t_helio_days)*DAY),yh,method='DOP853',rtol=1e-10,atol=1e-3)
    yh2=sh.y[:,-1]; t2=te+t_helio_days
    pm,vm=E.mars(np.array([ta]))
    V1,V2=lambert(yh2[None,:3],pm,np.array([(ta-t2)*DAY]))
    corr=np.linalg.norm(V1[0]-yh2[3:]); info['vinf_arr']=float(np.linalg.norm(V2[0]-vm[0]))
    return corr,info
