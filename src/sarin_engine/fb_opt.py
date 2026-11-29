from .fb import *
import sys, pickle, time
from scipy.optimize import minimize
SC=np.array([0.01,1e-3,1e-3,0.01,1e-3,0.1,1.0])   # scaled vars -> fb.unpack units
class Prob:
    def __init__(s,base,B,Bh,imin=28.5,hmin=100.0):
        s.base,s.B,s.Bh,s.imin,s.hmin=base,B,Bh,imin,hmin; s.cache={}
    def ev(s,z):
        k=tuple(np.round(z,12))
        if k not in s.cache:
            x=z*SC; t,r,v,ta=unpack(x,s.base)
            hm=np.linalg.norm(r-eph421.moon_geo(t)[0][0])-RM
            pb=perigee_back(t,r,v,s.B)
            if pb is None: s.cache[k]=dict(J=50,rl=0,h=hm,i=0,tl=0,dvl=50,corr=50,tf=0,ta=0,varr=99,C3=0,yl=None); return s.cache[k]
            tl,yl=pb; rl=np.linalg.norm(yl[:3]); vl=np.linalg.norm(yl[3:])
            corr,varr,C3=forward(t,r,v,s.B,s.Bh,ta)
            h=np.cross(yl[:3],yl[3:]); inc=np.degrees(np.arccos(h[2]/np.linalg.norm(h)))
            s.cache[k]=dict(J=vl-np.sqrt(muE/rl)+corr,dvl=vl-np.sqrt(muE/rl),corr=corr,rl=rl,h=hm,i=inc,tl=tl,tf=t,ta=ta,varr=varr,C3=C3,yl=yl)
        return s.cache[k]
    def f(s,z): return s.ev(z)['J']
    def cons(s):
        return [dict(type='eq',fun=lambda z:(s.ev(z)['rl']-r0)/10.0),
                dict(type='ineq',fun=lambda z:(s.ev(z)['h']-s.hmin)/10.0),
                dict(type='ineq',fun=lambda z:(s.ev(z)['i']-s.imin))]
def solve(base,B,Bh,z0=None,imin=28.5,iters=200):
    pr=Prob(base,B,Bh,imin)
    z0=np.zeros(7) if z0 is None else z0
    res=minimize(pr.f,z0,method='SLSQP',constraints=pr.cons(),options=dict(maxiter=iters,ftol=1e-7,eps=1e-3))
    return res,pr.ev(res.x)
if __name__=="__main__":
    w=sys.argv[1]; d=pickle.load(open(f'fb_{w}.pkl','rb'))
    base=d['base']; P=d['P']
    B=Bodies(P['t0']-10,P['t0']+20); Bh=HelioB(P['t0'],P['ta']+40)
    z0=d['x']/SC
    for imin in [0.0,28.5]:
        t=time.time(); res,o=solve(base,B,Bh,z0,imin)
        print(f"imin {imin}: J {o['J']:.4f} dvLEO {o['dvl']:.4f} corr {o['corr']*1000:.1f} m/s  LEOalt {o['rl']-RE:.1f} flyby {o['h']:.1f} km incl {o['i']:.1f}  launch {date(o['tl'])} flyby {date(o['tf'])} arrive {date(o['ta'])} vinf_arr {o['varr']:.2f} C3exit {o['C3']:.2f}  [{res.message}] {round(time.time()-t)}s",flush=True)
        pickle.dump(dict(z=res.x,o={k:v for k,v in o.items()},base=base,P=P),open(f'fbopt_{w}_{int(imin)}.pkl','wb'))
        z0=res.x
