"""Phase 1c analysis: launch windows of the direct and Moon-flyby families with loops, at five rocket budgets.

Reads only saved outputs (Phase 1, 1b, 1c local and Actions chains) and writes data/phase1c/phase1c_summary.json.
    python tools/phase1c_analyse.py
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sarin_engine.compare as C      # noqa: E402

FLAG = 60.0
D = ROOT / "data"


def j(p):
    return json.load(open(D / p))


def ok(r):
    return r and r.get("feasible") and r.get("extra_dv_ms") is not None and r["extra_dv_ms"] <= FLAG \
        and not r.get("flag_investigate")


def collect():
    direct_opt = j("compare/direct_solution_2035_refined.json")["total_dv_kms"] * 1000
    flyby_tot = 3570.54     # stored flyby departure total (Phase 1b comparison)
    # each anchor's own total: the 06-28 anchor of Phase 1b is the 06-28 00:10 fixed-date solution (3678.04 m/s),
    # not the refined optimum (06-27 12:10, 3676.91 m/s), which the Actions chains D28n2/D28n3 start from
    anchors = {"2035-06-28": j("compare/loops_2035_direct.json")["source_solution"]["single_burn_ms"],
               "2035-06-27": direct_opt,
               "2035-06-14": j("compare/direct_anchor_0614.json")["total_dv_kms"] * 1000,
               "2035-06-18": j("phase1c/direct_anchor_0618.json")["total_dv_kms"] * 1000,
               "2035-06-22": j("phase1c/direct_anchor_0622.json")["total_dv_kms"] * 1000}

    # direct, no loops: fixed-date curve, interpolated to whole days
    fam = [(r["launch_date"], r["total_dv_ms"]) for r in j("compare/direct_family_2035.json")["rows"] if r["feasible"]]
    fam += [(r["launch_epoch_tdb"][:10], r["total_dv_ms"])          # 0.5-day scan: lowest per calendar date
            for r in j("compare/direct_refine_scan_2035.json")["rows"] if r["feasible"]]
    curve = {}
    for d, c in fam:
        d = d[:10]
        curve[d] = min(c, curve.get(d, np.inf))
    xs = np.array([(np.datetime64(d) - np.datetime64("2035-01-01")).astype(int) for d in sorted(curve)])
    ys = np.array([curve[d] for d in sorted(curve)])
    direct_none = [(str(np.datetime64("2035-01-01") + np.timedelta64(int(k), "D")), float(np.interp(k, xs, ys)), "direct, no loops")
                   for k in range(xs.min(), xs.max() + 1)]
    direct_none.append((str(np.datetime64("2035-06-28")), direct_opt, "direct, no loops"))

    dl = []   # direct with loops: (date, total, label)
    for tag, f in (("2035-06-28", "compare/loops_2035_direct.json"), ("2035-06-14", "compare/loops_2035_direct_anchor_0614.json")):
        dl += [(r["launch_date"], anchors[tag] + r["extra_dv_ms"], f"anchor {tag[5:]}, {r['n_loops']} loop(s)")
               for r in j(f)["rows"] if ok(r)]
    for row in j("phase1c/direct_loops_anchor_0618_local.json")["anchors"]["0618"]["rows"]:
        for r in row["tries"]:
            if ok(r):
                dl.append((r["launch_date"], anchors["2035-06-18"] + r["extra_dv_ms"], f"anchor 06-18, {r['n_loops']} loop(s)"))
    fl = [("2035-06-25", flyby_tot, "flyby, no loops")]
    for f in ("loops/loops_2035.json", "loops/loops_2035_restarted.json", "loops/loops_2035_3loops_continuation.json",
              "phase1c/flyby_4loops_local_first.json", "phase1c/flyby_5loops_local_first.json"):
        fl += [(r["launch_date"], flyby_tot + r["extra_dv_ms"], f"flyby, {r['n_loops']} loops") for r in j(f)["rows"] if ok(r)]
    chains = {}
    for f in sorted(glob.glob(str(D / "phase1c/actions/*.json"))):
        c = json.load(open(f))
        if "rows" not in c:
            continue
        name = c["chain"]
        good = [r for r in c["rows"] if ok(r)]
        chains[name] = {"n_loops": c["n_loops"], "leads_tried": len(c["rows"]), "feasible": len(good),
                        "failed_leads": [r["lead_days"] for r in c["rows"] if not r["feasible"]],
                        "flagged_leads": [r["lead_days"] for r in c["rows"] if r["feasible"] and r["extra_dv_ms"] > FLAG]}
        if c["source"] == "stored":
            fl += [(r["launch_date"], flyby_tot + r["extra_dv_ms"], f"flyby, {r['n_loops']} loops") for r in good]
        else:
            a = c["departure_epoch_tdb"][:10]
            assert abs(c["source_total_ms"] - anchors[a]) < 0.1, (name, c["source_total_ms"], anchors[a])
            dl += [(r["launch_date"], anchors[a] + r["extra_dv_ms"], f"anchor {a[5:]}, {r['n_loops']} loop(s)") for r in good]
    return direct_opt, flyby_tot, anchors, direct_none, dl, fl, chains


def main():
    direct_opt, flyby_tot, anchors, dn, dl, fl, chains = collect()
    budgets = {"B1_flyby_opt_plus_50": flyby_tot + 50, "B2_direct_opt": direct_opt, "B3_direct_opt_plus_50": direct_opt + 50,
               "B3_plus_25": direct_opt + 75, "B3_plus_50": direct_opt + 100}
    out = {"direct_optimum_ms": round(direct_opt, 2), "flyby_total_ms": flyby_tot,
           "anchors_total_ms": {k: round(v, 2) for k, v in anchors.items()},
           "counting": "launch_window(): widest run of in-budget launch dates (lowest cost per date over all options in the "
                       "family), broken by a sampled over-budget date or by more than one unsampled date; span counts "
                       "calendar days from earliest to latest, bridged = unsampled dates inside the span",
           "chains": chains, "by_budget": {}, "per_anchor_B3": {}}
    for name, B in budgets.items():
        res = {"direct_no_loops": C.launch_window(dn, B), "direct_with_loops_best_of_all": C.launch_window(dn + dl, B),
               "flyby_with_loops": C.launch_window(fl, B, max_unsampled_gap_days=0)}
        res["flyby_with_loops_or_direct"] = C.launch_window(dn + dl + fl, B)
        out["by_budget"][name] = {"budget_ms": round(B, 2), **res}
    B3 = budgets["B3_direct_opt_plus_50"]
    for a in anchors:
        pts = [p for p in dl if p[2].startswith(f"anchor {a[5:]}")] + [(a, anchors[a], "anchor itself")]
        w = C.launch_window(pts, B3)
        med = float(np.median([p[1] for p in pts if p[1] <= B3])) if any(p[1] <= B3 for p in pts) else None
        out["per_anchor_B3"][a] = {**w, "median_total_ms": None if med is None else round(med, 2)}
    best = max(out["per_anchor_B3"].items(), key=lambda kv: (kv[1]["span_days"], -(kv[1]["median_total_ms"] or 1e9)))
    out["best_direct_anchor_B3"] = best[0]
    # tilt limit
    tl = j("phase1c/tilt_sensitivity_2035.json")["cases"]
    t24 = D / "phase1c/tilt_direct_lead24_local.json"     # run locally: the Actions job had no seed for it
    if t24.exists():
        tl = tl + [json.load(open(t24))]
    tilt = []
    for c in tl:
        caps = [b for b in c["by_cap"] if b["feasible"]]
        if not caps:
            continue
        base = 29.0 if c["family"] == "flyby" else 31.2
        b0 = next((b for b in caps if abs(b["cap_deg"] - base) < 1e-6), None)
        bb = min(caps, key=lambda b: b["net_ms"])
        tilt.append({"family": c["family"], "lead_days": c["lead_days"], "base_cap_deg": base,
                     "base_extra_ms": b0 and b0["extra_dv_ms"], "base_net_ms": b0 and b0["net_ms"],
                     "best_cap_deg": bb["cap_deg"], "best_net_ms": bb["net_ms"],
                     "net_gain_vs_base_ms": None if b0 is None else round(b0["net_ms"] - bb["net_ms"], 2),
                     "extra_range_ms": [min(b["extra_dv_ms"] for b in caps), max(b["extra_dv_ms"] for b in caps)]})
    out["tilt_limit"] = tilt
    out["points"] = {"direct_with_loops": [[d, round(c, 2), l] for d, c, l in sorted(dl)],
                     "flyby_with_loops": [[d, round(c, 2), l] for d, c, l in sorted(fl)],
                     "direct_no_loops_daily": [[d, round(c, 2)] for d, c, _ in dn]}
    (D / "phase1c/phase1c_summary.json").write_text(json.dumps(out, indent=1))
    for name, r in out["by_budget"].items():
        print(f"{name} ({r['budget_ms']} m/s):")
        for k in ("direct_no_loops", "direct_with_loops_best_of_all", "flyby_with_loops", "flyby_with_loops_or_direct"):
            w = r[k]
            print(f"   {k:32s} {w['span_days']:3d} days  {w['earliest']} .. {w['latest']}  bridged {len(w['bridged'])}")
    print("best direct anchor at B3:", out["best_direct_anchor_B3"], out["per_anchor_B3"][out["best_direct_anchor_B3"]])
    for a, w in out["per_anchor_B3"].items():
        print("  anchor", a, w["span_days"], w["earliest"], w["latest"], w["median_total_ms"])
    for t in tilt:
        print("tilt", t)
    print("chains", json.dumps(chains))


if __name__ == "__main__":
    main()
