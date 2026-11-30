from .lunar import *
from . import eph421
from .eph421 import Eph421
import sys, time
E=Eph421()
RPF=RM+100.0
WIN2={'2028':('2028-10-15','2029-01-27'),'2031':('2030-11-18','2031-03-08'),'2033':('2033-01-18','2033-07-29'),'2035':('2035-05-04','2035-08-28')}
def tday(s): return (Time(s,scale='tdb')-J0).jd
TOF=np.arange(90,451,3.0); C3L=np.concatenate([np.arange(-1.75,0,0.5),np.arange(0.25,30.5,1.0)])
PSI=np.radians(np.arange(0,360,5.0))
OPT={'2035':'2035-06-23','2037':'2037-09-08','2039':'2039-09-26','2041':'2041-10-21'}
# Other windows: centred on the engine's own best direct-launch date (web/explorer/cycle.json).
# The Moon flyby has not been run for these yet. Open questions for anyone to answer.
def _more_windows():
    import json, pathlib
    f = pathlib.Path(__file__).with_name('data') / 'cycle.json'
    if f.exists():
        for w in json.loads(f.read_text()):
            OPT.setdefault(w['date'][:4], w['date'][:10])
_more_windows()
def run(wname, progress=None):
    if wname not in OPT:
        raise SystemExit(f'Unknown window {wname}. Known: {sorted(OPT)}')
    c=tday(OPT[wname]); t0=c-75; t1=c+75
    TF=np.arange(t0,t1,0.25)
    rM,vM=eph421.moon_geo(TF)
    K=len(C3L); best=np.full((len(TF),K),np.inf); best180=np.full((len(TF),K),np.inf)
    info={}
    tau=np.zeros((len(TF),K))
    for it,tf in enumerate(TF):
        if progress is not None and it%10==0: progress(it/len(TF))
        r=rM[it]; vm=vM[it]; rn=np.linalg.norm(r); rh=r/rn
        te=tf+3.0
        pe,ve=E.earth(np.full(len(TOF),te)); pm,vmars=E.mars(te+TOF)
        V1,V2=lambert(pe,pm,TOF*DAY)
        Vreq=V1-ve; arr=np.linalg.norm(V2-vmars,axis=1)
        vel,val,rp=vel_for_asym(r,Vreq)
        val&=(arr<=5.65)[:,None]
        w=vel-vm  # (N,4,3)
        # incoming
        vp=np.sqrt(C3L+2*muE/r0); vtot=np.sqrt(C3L+2*muE/rn); vt=r0*vp/rn
        vr=np.sqrt(np.maximum(vtot**2-vt**2,0)); reach=vtot>=vt
        tau[it]=tof_from_perigee(C3L,rn)/DAY
        e1=np.cross(rh,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(rh,e1)
        td=np.cos(PSI)[:,None]*e1+np.sin(PSI)[:,None]*e2  # (P,3)
        vin=vr[:,None,None]*rh+vt[:,None,None]*td[None]  # (K,P,3)
        win=vin-vm
        vi=np.linalg.norm(win,axis=-1)  # K,P
        wf=w.reshape(-1,3); vo=np.linalg.norm(wf,axis=-1)  # M
        okm=val.reshape(-1)
        cosa=np.einsum('kpj,mj->kpm',win,wf)/(vi[...,None]*vo[None,None,:]+1e-12)
        al=np.arccos(np.clip(cosa,-1,1))
        ein=1+RPF*vi**2/muM; eout=1+RPF*vo**2/muM
        dcap=np.arcsin(1/ein)[...,None]+np.arcsin(1/eout)[None,None,:]
        dvp=np.abs(np.sqrt(vo**2+2*muM/RPF)[None,None,:]-np.sqrt(vi**2+2*muM/RPF)[...,None])
        extra=np.where(al>dcap,2*vo[None,None,:]*np.sin((al-dcap)/2),0)
        cf=dvp+extra
        cf=np.where(okm[None,None,:]&reach[:,None,None],cf,np.inf)
        tofm=np.repeat(TOF,4)
        c_all=cf.min(axis=(1,2)); c180=np.where((tofm<=180)[None,None,:],cf,np.inf).min(axis=(1,2))
        best[it]=dv_leo(C3L)+c_all; best180[it]=dv_leo(C3L)+c180
        # store argmin detail for the overall min
        k=np.argmin(best[it]); 
        if np.isfinite(best[it,k]):
            p,m=np.unravel_index(np.argmin(cf[k]),cf[k].shape)
            info[it]=dict(C3L=C3L[k],psi=PSI[p],tof=tofm[m],branch=m%4,vi=vi[k,p],vo=vo[m],alpha=al[k,p,m],dcap=dcap[k,p,m],dvp=dvp[k,p,m],extra=extra[k,p,m],rp_earth=rp.reshape(-1)[m],c3out=(Vreq[m//4]**2).sum())
    # direct per day
    D=np.arange(np.floor(t0),np.ceil(t1)+1,0.5)
    DD,TT=np.meshgrid(D,TOF,indexing='ij'); pe,ve=E.earth(DD); pm,vmr=E.mars(DD+TT)
    V1,V2=lambert(pe,pm,TT*DAY); C3=((V1-ve)**2).sum(-1); arr=np.linalg.norm(V2-vmr,axis=-1)
    C3d=np.where(arr<=5.65,C3,np.inf).min(1); C3d180=np.where((arr<=5.65)&(TT<=180),C3,np.inf).min(1)
    np.savez(f'w421_{wname}.npz',TF=TF,C3L=C3L,best=best,best180=best180,tau=tau,D=D,C3d=C3d,C3d180=C3d180)
    import pickle; pickle.dump(info,open(f'w421info_{wname}.pkl','wb'))
if __name__=="__main__":
    for w in sys.argv[1:]:
        t=time.time(); run(w); print(w,'done',round(time.time()-t),flush=True)
