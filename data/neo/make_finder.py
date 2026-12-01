"""Pack the rideshare survey (ride_*.jsonl) into finder.json for the web app's Asteroid Finder.
Per asteroid and launch day: push needed in 5 m/s steps (255 = over 1270 m/s or no path),
travel time in 10-day steps, and flyby speed in 0.1 km/s steps, each as base64 bytes."""
import base64, glob, json, sys
import numpy as np
src = sys.argv[1] if len(sys.argv) > 1 else "."
recs = [json.loads(l) for f in sorted(glob.glob(f"{src}/ride_[0-9].jsonl")) for l in open(f)]
t2 = {r["pdes"]: r for f in sorted(glob.glob(f"{src}/t2_[0-9].jsonl")) for l in open(f) for r in [json.loads(l)]}
recs = [dict(t2[r["pdes"]], H=r["H"], occ=r["occ"], level="T2") if r["pdes"] in t2 else dict(r, level="T1") for r in recs]
objs = []
for r in recs:
    dv = np.array(r["dv"])
    q = np.where(dv <= 1270, np.ceil(dv / 5), 255).astype(np.uint8)
    if q.min() == 255:
        continue
    t = np.clip(np.array(r["tof"]) // 10, 0, 255).astype(np.uint8)
    a = np.clip(np.round(np.array(r["arr"]) * 10), 0, 255).astype(np.uint8)
    e = lambda x: base64.b64encode(x.tobytes()).decode()
    o = dict(p=r["pdes"], H=r["H"], c=r["occ"], L=r["level"], d=e(q), t=e(t), a=e(a))
    if "dv_typical" in r:
        ty = np.array(r["dv_typical"])
        o["y"] = e(np.where(ty <= 1270, np.ceil(ty / 5), 255).astype(np.uint8))
    objs.append(o)
objs.sort(key=lambda o: o["p"])
json.dump(dict(t0="2027-01-01", n=len(recs[0]["dv"]), checked=len(recs), discovered="1 Dec 2025 to 30 Nov 2026",
               computed="1 Dec 2026", n_t2=len(t2), objs=objs), open("finder.json", "w"), separators=(",", ":"))
print(len(recs), "checked;", len(objs), "kept")
