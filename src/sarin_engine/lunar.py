from .core import *
def asymptote(r,v,mu=muE):
    h=np.cross(r,v); rn=np.linalg.norm(r,axis=-1,keepdims=True)
    ev=np.cross(v,h)/mu-r/rn; e=np.linalg.norm(ev,axis=-1,keepdims=True)
    nu=np.arccos(-1/e); eh=ev/e; hh=h/np.linalg.norm(h,axis=-1,keepdims=True)
    s=np.cos(nu)*eh+np.sin(nu)*np.cross(hh,eh)
    vi=np.sqrt(np.maximum((v*v).sum(-1,keepdims=True)-2*mu/rn,0))
    return s*vi
EG=1+np.logspace(-3,3,400)
def vel_for_asym(r,V,mu=muE):
    """r (3,), V (N,3) required asymptote vectors. returns vel (N,4,3), valid (N,4), rp (N,4)"""
    N=len(V); rn=np.linalg.norm(r); rh=r/rn
    vi=np.linalg.norm(V,axis=1); s=V/vi[:,None]; C3=vi**2
    phi=np.arccos(np.clip(s@rh,-1,1))
    n=np.cross(rh,s); n/=np.linalg.norm(n,axis=1)[:,None]
    out=np.full((N,4,3),np.nan); valid=np.zeros((N,4),bool); rps=np.full((N,4),np.nan)
    for b,Phi in enumerate([phi,2*np.pi-phi]):
        e=EG[None,:]; p=(mu/C3[:,None])*(e*e-1)
        nu=np.arccos(-1/e)-Phi[:,None]
        den=1+e*np.cos(nu); g=np.where(den>1e-9,p/np.maximum(den,1e-9)-rn,np.nan)
        sg=np.sign(g); ch=(sg[:,:-1]*sg[:,1:]<0)&np.isfinite(g[:,:-1])&np.isfinite(g[:,1:])
        tdir=np.cross(n,rh) if b==0 else -np.cross(n,rh)
        for k in range(2):
            idx=np.argmax(ch,axis=1); has=ch.any(1)
            if k==1:
                ch2=ch.copy(); ch2[np.arange(N),idx]=False; idx=np.argmax(ch2,axis=1); has=has&ch2.any(1)
            i=np.arange(N)
            e0,e1=EG[idx],EG[idx+1]; g0,g1=g[i,idx],g[i,idx+1]
            ee=e0-g0*(e1-e0)/(g1-g0)
            for _ in range(3):  # newton-free secant refine
                pp=(mu/C3)*(ee*ee-1); nn=np.arccos(-1/ee)-Phi; gg=pp/(1+ee*np.cos(nn))-rn
                d=1e-7*ee; pp2=(mu/C3)*((ee+d)**2-1); nn2=np.arccos(-1/(ee+d))-Phi; gg2=pp2/(1+(ee+d)*np.cos(nn2))-rn
                ee=ee-gg*d/np.where(gg2-gg==0,1e-30,gg2-gg)
            pp=(mu/C3)*(ee*ee-1); nn=np.arccos(-1/ee)-Phi
            vr=np.sqrt(mu/pp)*ee*np.sin(nn); vt=np.sqrt(mu/pp)*(1+ee*np.cos(nn))
            vel=vr[:,None]*rh+vt[:,None]*tdir
            rp=pp/(1+ee)
            ok=has&(rp>=r0)&(1+ee*np.cos(nn)>0)
            out[:,2*b+k]=vel; valid[:,2*b+k]=ok; rps[:,2*b+k]=rp
    return out,valid,rps
def tof_from_perigee(C3,r):
    """time from LEO perigee (r0) to radius r on outbound leg, C3 grid"""
    vp=np.sqrt(C3+2*muE/r0); e=r0*vp**2/muE-1; p=r0*(1+e)
    cosnu=np.clip((p/r-1)/e,-1,1); nu=np.arccos(cosnu)
    t=np.full_like(C3,np.nan)
    hy=e>1; el=e<1
    a=muE/np.maximum(np.abs(C3),1e-9)
    F=2*np.arctanh(np.sqrt((e[hy]-1)/(e[hy]+1))*np.tan(nu[hy]/2))
    t[hy]=np.sqrt(a[hy]**3/muE)*(e[hy]*np.sinh(F)-F)
    E=2*np.arctan(np.sqrt((1-e[el])/(1+e[el]))*np.tan(nu[el]/2))
    t[el]=np.sqrt(a[el]**3/muE)*(E-e[el]*np.sin(E))
    reach=(p/(1-np.minimum(e,0.999999))>=r)|(e>=1)
    t[~reach]=np.nan
    return t
if __name__=="__main__":
    rng=np.random.default_rng(0)
    r=np.array([3.8e5,0.5e5,0.3e5]); V=rng.normal(size=(6,3))*2
    vel,val,rp=vel_for_asym(r,V)
    for i in range(6):
        for j in range(4):
            if val[i,j]:
                a=asymptote(r,vel[i,j]); print(i,j,np.round(V[i],4),np.round(a,4),round(rp[i,j]))
    print(tof_from_perigee(np.array([-1.5,0,2,6,10.]),384400)/3600)
