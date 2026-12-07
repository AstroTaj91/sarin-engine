"""Loop-chain runner for any window (Phase 1d onward; Phase 1c used tools/phase1c_chain.py, 2035 only).

A chain solves one loop count from one departure, over a list of launch leads, warm-starting each lead from
the previous one (continuation). On a failure it retries from half a step back, then from the Kepler seed.
It stops after two failures in a row or once the extra burn passes 80 m/s.

    python tools/phase1c_chain.py loops --source stored --n 4 --leads 20:37:1 --out out/F4.json
    python tools/phase1c_chain.py loops --source data/compare/direct_anchor_0614.json --n 2 --leads 10:36:2 --out out/D14n2.json
    python tools/phase1c_chain.py tilt --source data/compare/direct_solution_2035_refined.json --n 2 --lead 24 \
        --caps 30.75,31.2,31.7,32.2,33.2 --seed-file data/compare/loops_2035_direct.json --out out/T24.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sarin_engine.loops as L                      # noqa: E402
from sarin_engine.fullmodel import Bodies           # noqa: E402

STOP_EXTRA_MS = 80.0


def asc(i):   # lost Earth-rotation help relative to 28.5 deg (protocol 1c, section 3)
    return 1.05 * 465.1 * (np.cos(np.radians(28.5)) - np.cos(np.radians(i)))


def leads_from(spec):
    a, b, s = (float(v) for v in spec.split(":"))
    return [round(x, 3) for x in np.arange(a, b + 1e-9, s)]


WINDOW = "2035"


def load_source(spec):
    return L.load_solution(WINDOW, None if spec == "stored" else spec)


def seed_from(file, date, n):
    if not file:
        return None
    rows = json.load(open(file))["rows"]
    for r in rows:
        if r["launch_date"] == date and r["n_loops"] == n and r["feasible"]:
            return r["x"]
    print(f"no feasible {n}-loop row on {date} in {file}: starting from the Kepler seed", flush=True)
    return None


def chain(args):
    sol = load_source(args.source)
    tN = L._days(sol["tli_epoch_tdb"])
    leads = leads_from(args.leads)
    Bod = Bodies(tN - max(leads) - 3.2 * max(leads) / args.n - 3, tN + 3)
    x = seed_from(args.seed_file, args.seed_date, args.n)
    out = {"chain": args.name, "window": WINDOW, "n_loops": args.n, "source": args.source,
           "departure_epoch_tdb": sol["tli_epoch_tdb"], "source_total_ms": round(sol.get("total_dv_kms", np.nan) * 1000, 2)
           if "total_dv_kms" in sol else None, "leads": leads, "rows": [],
           "method": "continuation in launch lead; on failure: half-step retry, then Kepler seed; stop after 2 failures in a row "
                     f"or extra > {STOP_EXTRA_MS} m/s"}
    fails, prev_lead = 0, None
    for lead in leads:
        t0 = time.time()
        attempts = []
        row, _ = L.solve_one(sol, args.n, tN - lead, x, Bod); attempts.append("warm" if x is not None else "kepler")
        if not row["feasible"] and x is not None and prev_lead is not None:
            rh, _ = L.solve_one(sol, args.n, tN - (lead + prev_lead) / 2, x, Bod); attempts.append("half-step")
            if rh["feasible"]:
                r2, _ = L.solve_one(sol, args.n, tN - lead, rh["x"], Bod)
                if r2["feasible"]:
                    row = r2
        if not row["feasible"] and x is not None:
            r3, _ = L.solve_one(sol, args.n, tN - lead, None, Bod); attempts.append("kepler")
            if r3["feasible"]:
                row = r3
        row.update(lead_days=lead, attempts=attempts, seconds=round(time.time() - t0))
        out["rows"].append(row)
        print(f"{args.name} lead {lead} n={args.n}: extra {row.get('extra_dv_ms')} apo {row.get('apogees_km')} "
              f"moon {row.get('moon_min_km')} incl {row.get('inclination_deg')} "
              f"{'OK' if row['feasible'] else 'FAILED ' + row['slsqp_message']} ({row['seconds']} s, {attempts})", flush=True)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=1))
        if row["feasible"]:
            x, fails, prev_lead = row["x"], 0, lead
            if row["extra_dv_ms"] > STOP_EXTRA_MS:
                print("extra above the stop level; chain ends", flush=True); break
        else:
            fails += 1
            if fails >= 2:
                print("two failures in a row; chain ends", flush=True); break


def tilt(args):
    sol = load_source(args.source)
    tN = L._days(sol["tli_epoch_tdb"])
    Bod = Bodies(tN - args.lead - 3.2 * args.lead / args.n - 3, tN + 3)
    date = L._iso(tN - args.lead)[:10]
    x0 = seed_from(args.seed_file, date, args.n)
    inc_src = L.LoopProblem(sol, 1, tN - 2, Bod).inc_src
    rec = {"chain": args.name, "family": "direct", "lead_days": args.lead, "launch_date": date, "n_loops": args.n,
           "source_inclination_deg": round(inc_src, 3), "by_cap": []}
    for cap in (float(c) for c in args.caps.split(",")):
        t0 = time.time()
        row, _ = L.solve_one(sol, args.n, tN - args.lead, x0, Bod, inc_max=cap)
        if not row["feasible"]:
            r2, _ = L.solve_one(sol, args.n, tN - args.lead, None, Bod, inc_max=cap)
            if r2["feasible"]:
                row = r2
        e, inc = row.get("extra_dv_ms"), row.get("inclination_deg")
        rec["by_cap"].append({"cap_deg": cap, "feasible": row["feasible"], "extra_dv_ms": e, "inclination_deg": inc,
                              "ascent_penalty_vs_source_ms": None if inc is None else round(asc(inc) - asc(inc_src), 2),
                              "net_ms": None if e is None else round(e + asc(inc) - asc(inc_src), 2),
                              "trims_ms": row.get("trims_ms")})
        print(f"{args.name} cap {cap}: extra {e} incl {inc} {'OK' if row['feasible'] else 'FAILED'} ({time.time()-t0:.0f} s)", flush=True)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("loops"); a.set_defaults(fn=chain)
    a.add_argument("--name", required=True); a.add_argument("--source", required=True)
    a.add_argument("--n", type=int, required=True); a.add_argument("--leads", required=True)
    a.add_argument("--seed-file"); a.add_argument("--seed-date"); a.add_argument("--out", required=True)
    t = sub.add_parser("tilt"); t.set_defaults(fn=tilt)
    t.add_argument("--name", required=True); t.add_argument("--source", required=True)
    t.add_argument("--n", type=int, required=True); t.add_argument("--lead", type=float, required=True)
    t.add_argument("--caps", required=True); t.add_argument("--seed-file"); t.add_argument("--out", required=True)
    for sp in (a, t):
        sp.add_argument("--window", default="2035")
    args = p.parse_args()
    WINDOW = args.window
    args.fn(args)
