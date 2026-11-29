from .fullmodel import *
def peri_state_from_patched(P,B):
    """lunar periapsis state (geocentric) from patched-conic geometry"""
    tf=P['tf']; rM,vM=eph421.moon_geo(tf); rM,vM=rM[0],vM[0]
    rn=np.linalg.norm(rM)
    vp=np.sqrt(P['c3']+2*muE/r0); vt=r0*vp/rn; vtot=np.sqrt(P['c3']+2*muE/rn); vr=np.sqrt(vtot**2-vt**2)
    # incoming velocity at moon from LEO state direction: recompute with the stored plane
    rh=rM/rn; qh=P['v']/np.linalg.norm(P['v']); ph=P['r']/r0
    n=np.cross(ph,qh); td=np.cross(n,rh); td/=np.linalg.norm(td)
    vin=vr*rh+vt*td; win=vin-vM
    # outgoing required: rebuild from Lambert at tf+3
    te=tf+3.0; pe,ve=E.earth(np.array([te])); pm,vm=E.mars(np.array([te+P['tof']]))
    V1,V2=lambert(pe,pm,np.array([P['tof']*DAY])); Vreq=V1[0]-ve[0]
    vel,val,rp=vel_for_asym(rM,Vreq[None,:])
    j=np.flatnonzero(val[0]); 
    w=vel[0,j]-vM; k=np.argmin(np.abs(np.linalg.norm(w,axis=1)-np.linalg.norm(win))); wout=w[k]
    vi=np.linalg.norm(win); vo=np.linalg.norm(wout); v=0.5*(vi+vo)
    ui,uo=win/vi,wout/vo; d=np.arccos(np.clip(ui@uo,-1,1))
    rpm=muM/v**2*(1/np.sin(d/2)-1)
    phat=(ui-uo)/np.linalg.norm(ui-uo)
    vpm=np.sqrt(v**2+2*muM/rpm); vdir=(ui+uo)/np.linalg.norm(ui+uo)
    return tf, rM+rpm*phat, vM+vpm*vdir, rpm-RM
def unpack(x,base):
    tp,pr,pv,ta0=base['tp'],base['pr'],base['pv'],base['ta']
    # x: dt(days), rotation of periapsis rel position (2 small angles), d_alt(km/1000), velocity rotation about rel pos (1), dv speed (km/s*0.01), dta(days)
    dt,a1,a2,dalt,g,dv,dta=x
    t=tp+dt; rM,vM=eph421.moon_geo(t); rM,vM=rM[0],vM[0]
    rel=pr-base['rM']; rr=np.linalg.norm(rel); u=rel/rr
    e1=np.cross(u,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(u,e1)
    u2=u+a1*e1+a2*e2; u2/=np.linalg.norm(u2)
    vrel=pv-base['vM']; vs=np.linalg.norm(vrel)
    # velocity perpendicular to u2, rotated by g about u2
    vd=vrel-(vrel@u2)*u2; vd/=np.linalg.norm(vd); vd2=vd*np.cos(g)+np.cross(u2,vd)*np.sin(g)
    r=rM+(rr+dalt*1000)*u2; v=vM+(vs+dv*0.01)*vd2
    return t,r,v,ta0+dta
def perigee_back(t,r,v,B,maxd=8.0):
    ev=lambda tt,y: np.dot(y[:3],y[3:]); ev.terminal=True; ev.direction=0
    evn=lambda tt,y: np.linalg.norm(y[:3])-RE; evn.terminal=True
    ev2=lambda tt,y: np.linalg.norm(y[:3]-B.m(t+tt/DAY))-RM; ev2.terminal=True
    s=solve_ivp(geo_rhs_t(B,t),(0,-maxd*DAY),np.concatenate([r,v]),method='DOP853',rtol=1e-11,atol=1e-5,events=[ev,evn],max_step=3600)
    if len(s.t_events[0])==0: return None
    y=s.y_events[0][0]; return t+s.t_events[0][0]/DAY, y
def geo_rhs_t(B,t0):
    f=geo_rhs(B)
    return lambda tt,y: f(t0*DAY+tt,y)
def forward(t,r,v,B,Bh,ta,t_exit=4.5,t_helio=40.0):
    s=solve_ivp(geo_rhs_t(B,t),(0,t_exit*DAY),np.concatenate([r,v]),method='DOP853',rtol=1e-11,atol=1e-5,max_step=1800)
    yg=s.y[:,-1]; te=t+t_exit
    pe,ve=E.earth(np.array([te])); yh=np.concatenate([yg[:3]+pe[0],yg[3:]+ve[0]])
    sh=solve_ivp(helio_rhs(Bh),(te*DAY,(te+t_helio)*DAY),yh,method='DOP853',rtol=1e-10,atol=1e-3)
    yh2=sh.y[:,-1]; t2=te+t_helio
    pm,vm=E.mars(np.array([ta])); V1,V2=lambert(yh2[None,:3],pm,np.array([(ta-t2)*DAY]))
    C3=np.dot(yg[3:],yg[3:])-2*muE/np.linalg.norm(yg[:3])
    return np.linalg.norm(V1[0]-yh2[3:]), float(np.linalg.norm(V2[0]-vm[0])), float(C3)
def objective(x,base,B,Bh,out=None):
    t,r,v,ta=unpack(x,base)
    if np.linalg.norm(r-eph421.moon_geo(t)[0][0])<RM+50: return 50.0
    pb=perigee_back(t,r,v,B)
    if pb is None: return 50.0
    tl,yl=pb; rl=np.linalg.norm(yl[:3]); vl=np.linalg.norm(yl[3:])
    dvl=vl-np.sqrt(muE/rl); pen=((rl-r0)/200.0)**2
    corr,varr,C3=forward(t,r,v,B,Bh,ta)
    J=dvl+corr+pen
    if out is not None: out.update(t_launch=tl,leo_alt=rl-RE,dv_leo=dvl,corr=corr,vinf_arr=varr,C3_exit=C3,flyby_alt=np.linalg.norm(r-eph421.moon_geo(t)[0][0])-RM,t_flyby=t,ta=ta,
                                   incl=np.degrees(np.arccos(np.cross(yl[:3],yl[3:])[2]/np.linalg.norm(np.cross(yl[:3],yl[3:])))),r_leo=yl[:3],v_leo=yl[3:])
    return J
