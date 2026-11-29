from .fb import *
from scipy.optimize import minimize
import pickle, time, sys
def direct_init(t0,tof):
    pe,ve=E.earth(np.array([t0])); pm,vm=E.mars(np.array([t0+tof]))
    V1,V2=lambert(pe,pm,np.array([tof*DAY])); V=V1[0]-ve[0]; C3=V@V; s=V/np.sqrt(C3)
    e=1+r0*C3/muE; nu=np.arccos(-1/e); vp=np.sqrt(C3+2*muE/r0)
    a=np.cross(s,[0,0,1.0]); a/=np.linalg.norm(a); b=np.cross(s,a)
    best=None
    for psi in np.radians(np.arange(0,360,2)):
        n=np.cos(psi)*a+np.sin(psi)*b; m=np.cross(n,s)
        p=np.cos(nu)*s-np.sin(nu)*m; q=np.cross(n,p)
        inc=np.degrees(np.arccos(n[2]))
        if inc>=28.6 and (best is None or inc<best[0]): best=(inc,p,q)
    inc,p,q=best
    return dict(t0=t0,r=r0*p,v=vp*q,ta=t0+tof,C3=C3)
SCd=np.array([0.01,1e-3,1e-3,1e-3,0.1,1.0])
def unpack_d(z,b):
    dt,a1,a2,g,dv,dta=z*SCd
    u=b['r']/r0; e1=np.cross(u,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(u,e1)
    u2=u+a1*e1+a2*e2; u2/=np.linalg.norm(u2)
    vd=b['v']-(b['v']@u2)*u2; vd/=np.linalg.norm(vd); vd2=vd*np.cos(g)+np.cross(u2,vd)*np.sin(g)
    return b['t0']+dt, r0*u2, (np.linalg.norm(b['v'])+dv*0.01*0+dv*0.01)*vd2, b['ta']+dta
class PD:
    def __init__(s,b,B,Bh): s.b,s.B,s.Bh=b,B,Bh; s.c={}
    def ev(s,z):
        k=tuple(np.round(z,12))
        if k not in s.c:
            t,r,v,ta=unpack_d(z,s.b); corr,varr,C3=forward(t,r,v,s.B,s.Bh,ta,t_exit=4.5)
            h=np.cross(r,v); s.c[k]=dict(J=np.linalg.norm(v)-vc+corr,dvl=np.linalg.norm(v)-vc,corr=corr,i=np.degrees(np.arccos(h[2]/np.linalg.norm(h))),t=t,ta=ta,varr=varr,C3=C3)
        return s.c[k]
if __name__=="__main__":
    w=sys.argv[1]; t0=float(sys.argv[2]); tof=float(sys.argv[3])
    b=direct_init(t0,tof); print('init C3',b['C3'])
    B=Bodies(t0-10,t0+20); Bh=HelioB(t0,b['ta']+60)
    pr=PD(b,B,Bh); t=time.time()
    res=minimize(lambda z:pr.ev(z)['J'],np.zeros(6),method='SLSQP',constraints=[dict(type='ineq',fun=lambda z:pr.ev(z)['i']-28.5)],options=dict(maxiter=200,ftol=1e-8,eps=1e-3))
    o=pr.ev(res.x)
    print(f"direct: J {o['J']:.4f} dvLEO {o['dvl']:.4f} corr {o['corr']*1000:.1f} incl {o['i']:.1f} launch {date(o['t'])} arrive {date(o['ta'])} vinf {o['varr']:.2f} C3exit {o['C3']:.2f} [{res.message}] {round(time.time()-t)}s")
    pickle.dump(o,open(f'fd_{w}_{sys.argv[2]}.pkl','wb'))
