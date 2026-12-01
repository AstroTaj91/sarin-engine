"""Rideshare survey: for each daily trans-lunar injection (TLI) date, the small satellite's own
speed change (m/s) to turn a host's lunar trajectory into a flyby of each new near-Earth asteroid."""
import sys, json, time, warnings, numpy as np
warnings.filterwarnings('ignore'); np.seterr(all='ignore')
from sarin_engine import neo
from sarin_engine.search421 import tday
part, nparts = int(sys.argv[1]), int(sys.argv[2])
rows = [r for r in neo.load_sbdb('new_neos.json')
        if r.get('condition_code') not in (None, '') and int(r['condition_code']) <= 5 and float(r['i']) < 90]
rows = rows[part::nparts]
tli = np.arange(tday('2027-01-01'), tday('2032-01-01'), 1.0)
out = open(f'ride_{part}.jsonl', 'w')
for k, r in enumerate(rows):
    t = time.time()
    ast = neo.Asteroid(r)
    TF, b, d = neo.rideshare(ast, tli)
    ms = np.where(np.isfinite(b), np.round(b * 1000), 99999).astype(int)
    i = int(np.argmin(ms))
    tof = [int(x['tof']) if x else 0 for x in d]
    arr = [round(x['arr'], 2) if x else 0 for x in d]
    rec = dict(pdes=r['pdes'], H=float(r['H']) if r.get('H') else None, occ=int(r['condition_code']),
               dv=ms.tolist(), tof=tof, arr=arr, best=dict(dv=int(ms[i]), tli=neo.date(tli[i]), **(d[i] or {})))
    out.write(json.dumps(rec) + '\n'); out.flush()
    print(k, r['pdes'], ms[i], neo.date(tli[i]), round(time.time() - t, 1), flush=True)
