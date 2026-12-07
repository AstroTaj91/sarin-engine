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


def reason(r):
    """Why a solve does not count (protocol 1c section 2): derived from the saved row."""
    if r.get("feasible"):
        return "flagged: extra above 60 m/s" if r["extra_dv_ms"] > FLAG else None
    if r.get("extra_dv_ms") is None:
        return "no trajectory (apsis not reached or Earth impact)"
    why = []
    if r.get("inclination_deg") is not None and not (28.5 - 1e-3 <= r["inclination_deg"] <= r.get("inclination_cap_deg", 99) + 1e-3):
        why.append("inclination")
    if any(not (119_900 <= a <= 450_100) for a in r.get("apogees_km", [])):
        why.append("apogee range")
    if r.get("moon_min_km") is not None and r["moon_min_km"] < 65_999:
        why.append("Moon distance")
    if any(p < 179.5 for p in r.get("perigee_alts_km", [])[:-1]):
        why.append("intermediate perigee")
    if r.get("perigee_alts_km") and abs(r["perigee_alts_km"][-1] - 200) > 0.1:
        why.append("launch perigee not reached")
    return ", ".join(why) or "launch time not matched / not converged"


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
    direct_none.append(("2035-06-27", round(direct_opt, 2), "direct, no loops (optimum, 06-27 12:10)"))

    dl = []   # direct with loops: (date, total, label)
    for tag, f in (("2035-06-28", "compare/loops_2035_direct.json"), ("2035-06-14", "compare/loops_2035_direct_anchor_0614.json")):
        dl += [(r["launch_date"], anchors[tag] + r["extra_dv_ms"] if ok(r) else np.inf, f"anchor {tag[5:]}, {r['n_loops']} loop(s)")
               for r in j(f)["rows"]]
    for row in j("phase1c/direct_loops_anchor_0618_local.json")["anchors"]["0618"]["rows"]:
        for r in row["tries"]:
            dl.append((r["launch_date"], anchors["2035-06-18"] + r["extra_dv_ms"] if ok(r) else np.inf,
                       f"anchor 06-18, {r['n_loops']} loop(s)"))
    fl = [("2035-06-25", flyby_tot, "flyby, no loops")]
    for f in ("loops/loops_2035.json", "loops/loops_2035_restarted.json", "loops/loops_2035_3loops_continuation.json",
              "phase1c/flyby_4loops_local_first.json", "phase1c/flyby_5loops_local_first.json"):
        fl += [(r["launch_date"], flyby_tot + r["extra_dv_ms"] if ok(r) else np.inf, f"flyby, {r['n_loops']} loops")
               for r in j(f)["rows"]]
    chains = {}
    for f in sorted(glob.glob(str(D / "phase1c/actions/*.json"))):
        c = json.load(open(f))
        if "rows" not in c:
            continue
        name = c["chain"]
        rows = c["rows"]
        last = rows[-1] if rows else None
        if last is None:
            end = "no lead finished"
        elif len(rows) == len(c["leads"]):
            end = "all planned leads done"
        elif last["feasible"] and last["extra_dv_ms"] > 80:
            end = "stop rule: extra above 80 m/s"
        elif len(rows) >= 2 and not rows[-1]["feasible"] and not rows[-2]["feasible"]:
            end = "stop rule: two failures in a row"
        else:
            end = "cut off (job time limit): the earliest date is censored"
        chains[name] = {"n_loops": c["n_loops"], "departure": c["departure_epoch_tdb"], "leads_planned": c["leads"],
                        "leads_done": [r["lead_days"] for r in rows], "counted": sum(ok(r) for r in rows), "end": end,
                        "not_counted": {str(r["lead_days"]): reason(r) for r in rows if not ok(r)}}
        lab = (f"flyby, {c['n_loops']} loops" if c["source"] == "stored"
               else f"anchor {c['departure_epoch_tdb'][5:10]}, {c['n_loops']} loop(s)")
        base = flyby_tot if c["source"] == "stored" else anchors[c["departure_epoch_tdb"][:10]]
        if c["source"] != "stored":
            assert abs(c["source_total_ms"] - base) < 0.1, (name, c["source_total_ms"], base)
        pts = [(r["launch_date"], base + r["extra_dv_ms"] if ok(r) else np.inf, lab) for r in rows]
        (fl if c["source"] == "stored" else dl).extend(pts)
    return direct_opt, flyby_tot, anchors, direct_none, dl, fl, chains


def nloops(label):
    import re
    m = re.search(r"(\d) loop", label)
    return int(m.group(1)) if m else 0


def main():
    direct_opt, flyby_tot, anchors, dn, dl, fl, chains = collect()
    budgets = {"B1_flyby_opt_plus_50": round(flyby_tot + 50, 2), "B2_direct_opt": round(direct_opt, 2),
               "B3_direct_opt_plus_50": round(direct_opt + 50, 2), "B3_plus_25": round(direct_opt + 75, 2),
               "B3_plus_50": round(direct_opt + 100, 2)}
    censored = {"B3_plus_25", "B3_plus_50"}     # audit finding 2: the direct curve ends at 06-04 and extras > 60 m/s are flagged
    out = {"direct_optimum_ms": round(direct_opt, 2), "direct_optimum_epoch_tdb": "2035-06-27T12:10:16.791",
           "flyby_total_ms": flyby_tot, "anchors_total_ms": {k: round(v, 2) for k, v in anchors.items()},
           "counting": "compare.launch_window(): widest run of in-budget launch dates (lowest cost per date over the options "
                       "named), broken by a solved date that failed, was flagged (> 60 m/s) or is over budget, or by more than "
                       "one unsampled date. span_days counts calendar days earliest..latest; sampled_days counts solved dates; "
                       "bridged lists unsampled dates inside the span. Flyby-only windows bridge nothing (1-day grid).",
           "censored_budgets": sorted(censored), "chains": chains, "by_budget": {}, "per_anchor_B3": {}}
    for name, B in budgets.items():
        res = {"direct_no_loops": C.launch_window(dn, B),
               "direct_with_loops_up_to_3": C.launch_window(dn + [p for p in dl if nloops(p[2]) <= 3], B),
               "direct_with_loops_all": C.launch_window(dn + dl, B),
               "flyby_with_loops_up_to_3": C.launch_window([p for p in fl if nloops(p[2]) <= 3], B, max_unsampled_gap_days=0),
               "flyby_with_loops_all": C.launch_window(fl, B, max_unsampled_gap_days=0),
               "either_route": C.launch_window(dn + dl + fl, B)}
        out["by_budget"][name] = {"budget_ms": B, "censored": name in censored, **res}
    B3 = budgets["B3_direct_opt_plus_50"]
    for a in anchors:
        mine = [p for p in dl if p[2].startswith(f"anchor {a[5:]}")]
        day_before = str(np.datetime64(a) - np.timedelta64(1, "D"))     # a 1-day lead is below the shortest loop
        pts = mine + [(a, anchors[a], "anchor itself"), (day_before, np.inf, "1-day lead: no loop fits")]
        w = C.launch_window(pts, B3)
        inb = [p[1] for p in pts if p[1] <= B3 + 0.005]
        out["per_anchor_B3"][a] = {**w, "solved_dates": len({p[0] for p in mine}),
                                   "median_total_ms": round(float(np.median(inb)), 2) if inb else None}
    best = max(out["per_anchor_B3"].items(), key=lambda kv: (kv[1]["span_days"], -(kv[1]["median_total_ms"] or 1e9)))
    out["best_direct_anchor_B3"] = best[0]
    out["best_direct_anchor_rule"] = ("widest calendar span of one window at B3 (anchors are solved on 1- or 2-day grids, so "
                                      "sampled-day counts would favour the daily one); ties to the lower median total")
    # tilt limit: merge every saved case by (family, lead)
    cases = {}
    files = [D / "phase1c/tilt_sensitivity_2035.json"] + sorted(D.glob("phase1c/tilt_direct_*.json"))
    for f in files:
        d = json.load(open(f))
        for c in (d["cases"] if "cases" in d else [d]):
            k = (c["family"], float(c["lead_days"]))
            cases.setdefault(k, {"family": c["family"], "lead_days": float(c["lead_days"]),
                                 "source_inclination_deg": c["source_inclination_deg"], "by_cap": []})
            cases[k]["by_cap"] += c["by_cap"]
    tilt = []
    for c in cases.values():
        caps = sorted((b for b in c["by_cap"] if b["feasible"]), key=lambda b: b["cap_deg"])
        if not caps:
            continue
        base = 29.0 if c["family"] == "flyby" else 31.2
        b0 = next((b for b in caps if abs(b["cap_deg"] - base) < 1e-6), None)
        bb = min(caps, key=lambda b: b["net_ms"])
        tilt.append({"family": c["family"], "lead_days": c["lead_days"], "source_inclination_deg": c["source_inclination_deg"],
                     "base_cap_deg": base, "base_extra_ms": b0 and b0["extra_dv_ms"], "base_net_ms": b0 and b0["net_ms"],
                     "best_cap_deg": bb["cap_deg"], "best_net_ms": bb["net_ms"],
                     "net_gain_vs_base_ms": None if b0 is None else round(b0["net_ms"] - bb["net_ms"], 2),
                     "caps_tested_deg": [b["cap_deg"] for b in caps],
                     "net_by_cap_ms": {str(b["cap_deg"]): b["net_ms"] for b in caps},
                     "extra_by_cap_ms": {str(b["cap_deg"]): b["extra_dv_ms"] for b in caps},
                     "failed_caps_deg": [b["cap_deg"] for b in c["by_cap"] if not b["feasible"]]})
    tilt.sort(key=lambda t: (t["family"], t["lead_days"]))
    out["tilt_limit"] = tilt
    out["points"] = {"direct_with_loops": [[d, round(c, 2), l] for d, c, l in sorted(dl)],
                     "flyby_with_loops": [[d, round(c, 2), l] for d, c, l in sorted(fl)],
                     "direct_no_loops_daily": [[d, round(c, 2)] for d, c, _ in dn]}
    (D / "phase1c/phase1c_summary.json").write_text(json.dumps(out, indent=1))
    for name, r in out["by_budget"].items():
        print(f"{name} ({r['budget_ms']} m/s){' CENSORED' if r['censored'] else ''}:")
        for key in ("direct_no_loops", "direct_with_loops_up_to_3", "direct_with_loops_all", "flyby_with_loops_up_to_3",
                    "flyby_with_loops_all", "either_route"):
            w = r[key]
            print(f"   {key:28s} span {w['span_days']:3d}  sampled {w['sampled_days']:3d}  {w['earliest']} .. {w['latest']}  "
                  f"bridged {len(w['bridged'])}")
    print("best direct anchor at B3:", out["best_direct_anchor_B3"])
    for a, w in out["per_anchor_B3"].items():
        print("  anchor", a, "span", w["span_days"], "sampled", w["sampled_days"], w["earliest"], w["latest"], "median", w["median_total_ms"])
    for t in tilt:
        print("tilt", t["family"], t["lead_days"], "best cap", t["best_cap_deg"], "gain vs base", t["net_gain_vs_base_ms"], t["net_by_cap_ms"])
    for n, c in chains.items():
        print("chain", n, c["counted"], "/", len(c["leads_done"]), c["end"])


if __name__ == "__main__":
    main()
