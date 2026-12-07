"""Phase 1d: direct optimum and fixed-date direct launches for one window (docs/protocols/phase1d_windows_2037_2041.md).

    python tools/phase1d_direct.py --window 2037 --outdir out/2037
writes direct_family_<w>.json, direct_refine_<w>.json and direct_optimum_<w>.json (the anchor for loop chains).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sarin_engine.compare as C        # noqa: E402
import sarin_engine.loops as L          # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--window", required=True)
p.add_argument("--outdir", required=True)
a = p.parse_args()
out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
fam = C.direct_family(a.window, out, half_width=24, step=2, progress=lambda s: print(s, flush=True))
(out / f"direct_family_{a.window}.json").write_text(json.dumps(fam, indent=1, default=str))
rows = [r for r in fam["rows"] if r["feasible"]]
best_date = min(rows + [{"launch_date": fam["optimum"]["tli_epoch_tdb"][:10], "total_dv_ms": fam["optimum"]["total_dv_kms"] * 1000}],
                key=lambda r: r["total_dv_ms"])
center = L._days(fam["optimum"]["tli_epoch_tdb"]) if best_date["launch_date"] == fam["optimum"]["tli_epoch_tdb"][:10] \
    else L._days(best_date["launch_date"] + fam["optimum"]["tli_epoch_tdb"][10:])
print("refine around", best_date, flush=True)
ref = C.refine_direct_optimum(a.window, center, half_width=2.0, step=0.5, progress=lambda s: print(s, flush=True))
(out / f"direct_refine_{a.window}.json").write_text(json.dumps({k: v for k, v in ref.items() if k != "best"}, indent=1, default=str))
best = dict(ref["best"]); best["window"] = a.window
if fam["optimum"]["total_dv_kms"] < best["total_dv_kms"]:
    best = dict(fam["optimum"]); best["window"] = a.window
(out / f"direct_optimum_{a.window}.json").write_text(json.dumps(best, indent=1, default=str))
print(f"direct optimum {a.window}: {best['tli_epoch_tdb']} total {best['total_dv_kms']*1000:.2f} m/s "
      f"incl {best['parking_inclination_deg']:.2f}", flush=True)
