"""Phase 1d analysis: launch windows for 2037, 2039 and 2041 with the Phase 1c counting.

Reads data/phase1d/<window>/ (committed by the phase1d-batch workflow) and writes data/phase1d/phase1d_summary.json.
    python tools/phase1d_analyse.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sarin_engine.compare as C      # noqa: E402
import sarin_engine.loops as L        # noqa: E402

FLAG = 60.0
D = ROOT / "data" / "phase1d"


def asc(i):
    return 1.05 * 465.1 * (np.cos(np.radians(28.5)) - np.cos(np.radians(i)))


def ok(r):
    return r and r.get("feasible") and r.get("extra_dv_ms") is not None and r["extra_dv_ms"] <= FLAG


def nloops(label):
    m = re.search(r"(\d) loop", label)
    return int(m.group(1)) if m else 0


def window(w):
    d = D / w
    flyby = L.load_solution(w)
    fly_tot = (flyby["departure_dv_kms"] + flyby.get("residual_correction_kms", 0.0)) * 1000   # like direct totals: burn + correction
    fam = json.load(open(d / f"direct_family_{w}.json"))
    ref = json.load(open(d / f"direct_refine_{w}.json"))
    opt = json.load(open(d / f"direct_optimum_{w}.json"))
    dopt = opt["total_dv_kms"] * 1000
    # direct with no loops: solved fixed dates only (2-day family grid, 0.5-day refine scan); a failed solve is a
    # sampled date over budget, so it breaks a window (Fable 5.2 Phase 1d check, item 1); one unsampled day is bridged
    pts = {}
    for r in fam["rows"]:
        c = r["total_dv_ms"] if r["feasible"] else np.inf
        pts[r["launch_date"]] = min(c, pts.get(r["launch_date"], np.inf))
    for r in ref["rows"]:
        k = r["launch_epoch_tdb"][:10]
        pts[k] = min(r["total_dv_ms"] if r["feasible"] else np.inf, pts.get(k, np.inf))
    k = opt["tli_epoch_tdb"][:10]; pts[k] = min(dopt, pts.get(k, np.inf))
    dn = [(d, c, "direct, no loops") for d, c in sorted(pts.items())]
    fl = [(flyby["tli_epoch_tdb"][:10], fly_tot, "flyby, no loops")]
    dl, chains = [], {}
    for f in sorted(d.glob("[FD]*n*.json")):
        c = json.load(open(f)); rows = c["rows"]
        fam_ = "flyby" if c["source"] == "stored" else "direct"
        base = fly_tot if fam_ == "flyby" else c["source_total_ms"]
        pts = [(r["launch_date"], base + r["extra_dv_ms"] if ok(r) else np.inf, f"{fam_}, {c['n_loops']} loop(s)") for r in rows]
        (fl if fam_ == "flyby" else dl).extend(pts)
        last = rows[-1] if rows else None
        end = ("no lead finished" if last is None else "all planned leads done" if len(rows) == len(c["leads"])
               else "stop rule: extra above 80 m/s" if last["feasible"] and last["extra_dv_ms"] > 80
               else "stop rule: two failures in a row" if len(rows) >= 2 and not rows[-1]["feasible"] and not rows[-2]["feasible"]
               else "cut off (cancelled or job time limit)")
        chains[c["chain"]] = {"counted": sum(ok(r) for r in rows), "done": len(rows), "end": end,
                              "earliest_counted_lead": max([r["lead_days"] for r in rows if ok(r)], default=None)}
    budgets = {"B1_flyby_plus_50": round(fly_tot + 50, 2), "B2_direct_opt": round(dopt, 2), "B3_direct_opt_plus_50": round(dopt + 50, 2)}
    res = {"flyby_total_ms": round(fly_tot, 2), "flyby_departure_tdb": flyby["tli_epoch_tdb"],
           "flyby_parking_inclination_deg": round(flyby["parking_inclination_deg"], 2),
           "direct_optimum_ms": round(dopt, 2), "direct_optimum_tdb": opt["tli_epoch_tdb"],
           "direct_parking_inclination_deg": round(opt["parking_inclination_deg"], 2),
           "saving_ms": round(dopt - fly_tot, 2),
           "ascent_penalty_difference_ms": round(asc(flyby["parking_inclination_deg"]) - asc(opt["parking_inclination_deg"]), 1),
           "budgets": budgets, "chains": chains, "by_budget": {}}
    for name, B in budgets.items():
        res["by_budget"][name] = {
            "direct_no_loops": C.launch_window(dn, B),
            "direct_with_loops": C.launch_window(dn + dl, B),
            "direct_with_loops_up_to_3": C.launch_window(dn + [p for p in dl if nloops(p[2]) <= 3], B),
            "flyby_with_loops": C.launch_window(fl, B, max_unsampled_gap_days=0),
            "flyby_with_loops_up_to_3": C.launch_window([p for p in fl if nloops(p[2]) <= 3], B, max_unsampled_gap_days=0),
            "either_route": (C.launch_window(dn + dl + fl, B) if abs(flyby["parking_inclination_deg"] - opt["parking_inclination_deg"]) < 5
                             else {"span_days": None, "note": "not stated: the two routes leave from different parking orbits"})}
    return res


def main():
    out = {"counting": "as Phase 1c (compare.launch_window); failed or flagged (> 60 m/s) dates break windows; "
                       "early edges are lower bounds where solves stop at the evaluation limit", "windows": {}}
    for w in ("2037", "2039", "2041"):
        if not (D / w / f"direct_optimum_{w}.json").exists():
            print(w, "missing direct results"); continue
        r = window(w); out["windows"][w] = r
        print(f"{w}: flyby {r['flyby_total_ms']} ({r['flyby_departure_tdb'][:10]}, incl {r['flyby_parking_inclination_deg']}), "
              f"direct {r['direct_optimum_ms']} ({r['direct_optimum_tdb'][:10]}, incl {r['direct_parking_inclination_deg']}), "
              f"saving {r['saving_ms']} m/s, ascent-penalty difference {r['ascent_penalty_difference_ms']} m/s")
        for b, v in r["by_budget"].items():
            print(f"  {b} ({r['budgets'][b]}): " + "; ".join(
                f"{k} {v[k]['span_days']} ({v[k].get('earliest')}..{v[k].get('latest')}, sampled {v[k].get('sampled_days')})" for k in
                ("direct_no_loops", "direct_with_loops", "direct_with_loops_up_to_3", "flyby_with_loops", "either_route")))
        for n, c in r["chains"].items():
            print(f"    chain {n}: {c['counted']}/{c['done']} counted, earliest lead {c['earliest_counted_lead']}, {c['end']}")
    (D / "phase1d_summary.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
