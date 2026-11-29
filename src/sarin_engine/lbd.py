from .core import *
import pickle
def lunar_by_day(r,key,loops):
    TF,best,tau=r['TF'],r[key],r['tau']; D=r['D']
    L=(TF[:,None]-tau).ravel(); C=best.ravel(); ok=np.isfinite(C)&np.isfinite(L); L,C=L[ok],C[ok]
    out=np.full(len(D),np.inf)
    for i,d in enumerate(D):
        m=(L>=d)&(L<d+(loops if loops else 0.5))
        if m.any(): out[i]=C[m].min()
    return out
def span(D,feas):
    idx=np.flatnonzero(feas); 
    return (D[idx[0]],D[idx[-1]]) if len(idx) else (None,None)
