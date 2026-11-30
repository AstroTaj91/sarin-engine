"""Plain-language and machine-readable results of a fast survey (trust level T1)."""
from __future__ import annotations

import numpy as np

from .core import date, dv_leo, muE, r0, vc


def _c3_from_dv(dv):
    return (dv + vc) ** 2 - 2 * muE / r0


def result(path: str, window: str) -> dict:
    """Summary of a survey .npz as plain numbers. T1 = patched conics; not yet full model or GMAT."""
    z = np.load(path)
    i = int(np.argmin(z["C3d"]))
    c3_direct = float(z["C3d"][i])
    dv_direct = float(dv_leo(c3_direct))
    per_flyby = z["best"].min(axis=1)
    k = int(np.argmin(per_flyby))
    dv_moon = float(per_flyby[k])
    c3_moon = float(_c3_from_dv(dv_moon))
    ok = np.isfinite(per_flyby)
    return {
        "window": str(window),
        "trust_level": "T1",
        "direct": {"c3": round(c3_direct, 2), "dv_ms": round(dv_direct * 1000), "launch_date": date(float(z["D"][i]))},
        "moon": {"c3_equivalent": round(c3_moon, 2), "dv_ms": round(dv_moon * 1000), "flyby_date": date(float(z["TF"][k]))},
        "saving_ms": round((dv_direct - dv_moon) * 1000),
        "c3_reduction_pct": round((1 - c3_moon / c3_direct) * 100),
        "curve": {
            "direct_dates": [date(float(t)) for t in z["D"][::2]],
            "direct_c3": [None if not np.isfinite(v) else round(float(v), 2) for v in z["C3d"][::2]],
            "flyby_dates": [date(float(t)) for t in z["TF"][::4]],
            "moon_c3": [None if not o else round(float(_c3_from_dv(v)), 2) for v, o in zip(per_flyby[::4], ok[::4])],
        },
    }


def summarise(path: str, window: str) -> str:
    r = result(path, window)
    d, m = r["direct"], r["moon"]
    lines = [
        f"Mars window {window}, fast survey (trust level T1)",
        f"  Best direct launch:      C3 {d['c3']:5.2f} km^2/s^2, burn from Earth orbit {d['dv_ms']:6.0f} m/s",
        f"  Best with a Moon flyby:  C3 {m['c3_equivalent']:5.2f} km^2/s^2 equivalent, burn {m['dv_ms']:6.0f} m/s",
    ]
    if r["saving_ms"] > 1:
        lines.append(f"  The Moon saves about {r['saving_ms']} m/s ({r['c3_reduction_pct']}% less launch energy).")
        lines.append("  Next: check it in the full model and in GMAT before you call it a result.")
    else:
        lines.append("  The Moon does not help in this window. That is a result too: write it down.")
    return "\n".join(lines)
