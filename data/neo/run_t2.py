"""T2: redo the rideshare grid for the promising asteroids with perturbed (n-body) asteroid paths."""
import sys, json, glob, time, warnings, numpy as np
warnings.filterwarnings('ignore'); np.seterr(all='ignore')
from sarin_engine import neo
from sarin_engine.search421 import tday
LIM = int(sys.argv[3]) if len(sys.argv) > 3 else 300
part, nparts = int(sys.argv[1]), int(sys.argv[2])
rows = {r['pdes']: r for r in neo.load_sbdb('new_neos.json')}
t1 = [json.loads(l) for f in sorted(glob.glob('ride_[0-9].jsonl')) for l in open(f)]
pick = sorted([r['pdes'] for r in t1 if r['best']['dv'] <= LIM])[part::nparts]
tli = np.arange(tday('2027-01-01'), tday('2032-01-01'), 1.0)
out = open(f't2_{part}.jsonl', 'w')
for k, p in enumerate(pick):
    t = time.time()
    ast = neo.NBodyAsteroid(rows[p], t_end=tday('2034-06-01'), t_start=tday('2026-01-01'))
    TF, b, d, ty = neo.rideshare(ast, tli, return_typical=True)
    ms = np.where(np.isfinite(b), np.round(b * 1000), 99999).astype(int)
    i = int(np.argmin(ms))
    tys = np.where(np.isfinite(ty), np.round(ty * 1000), 99999).astype(int)
    rec = dict(pdes=p, dv=ms.tolist(), dv_typical=tys.tolist(), tof=[int(x['tof']) if x else 0 for x in d],
               arr=[round(x['arr'], 2) if x else 0 for x in d], best=dict(dv=int(ms[i]), tli=neo.date(tli[i]), **(d[i] or {})))
    out.write(json.dumps(rec) + '\n'); out.flush()
    print(k, p, ms[i], neo.date(tli[i]), round(time.time() - t, 1), flush=True)
