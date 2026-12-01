import json

import numpy as np
import pytest

from sarin_engine.gmat import load_solution, solutions
from sarin_engine.publish import card, gather, kit


def _fake_survey(path):
    """Minimal survey file with the arrays report.result() reads."""
    TF = np.arange(2700.0, 2760.0, 0.25)
    D = np.arange(2700.0, 2761.0, 0.5)
    C3d = 10.5 + 0.001 * (D - 2731.0) ** 2
    best = np.full((len(TF), 3), np.inf)
    best[:, 1] = 3.60 + 0.0001 * (TF - 2732.0) ** 2
    np.savez(path, TF=TF, C3L=np.array([0.0, 1.0, 2.0]), best=best, best180=best, tau=np.zeros_like(best),
             D=D, C3d=C3d, C3d180=C3d)


def _fake_optimize(path, window="2035", t2_ok=True):
    sol = dict(solutions()["2035"], window=window)
    r = {
        "window": window, "trust_level": "T2" if t2_ok else "T1",
        "moon": {"launch_date": "2035-06-25", "flyby_date": "2035-06-26", "arrival_date": "2036-01-05",
                 "departure_dv_ms": 3570.5, "total_dv_ms": 3570.5, "c3_equivalent": 9.0, "flyby_altitude_km": 123.7,
                 "arrival_vinf_kms": 2.68, "inclination_deg": 28.5, "residual_ms": 0.01},
        "direct": {"launch_date": "2035-06-24", "arrival_date": "2036-01-06", "departure_dv_ms": 3678.8,
                   "total_dv_ms": 3678.8, "c3": 10.4, "arrival_vinf_kms": 2.70, "inclination_deg": 30.4,
                   "residual_ms": 0.0},
        "saving_ms": 108.3, "c3_reduction_pct": 13.0,
        "t2_checks": {"flyby_optimum_found": t2_ok, "inclination_ok": True},
        "solution_for_gmat": sol,
    }
    path.write_text(json.dumps(r))
    return r


def test_load_solution_accepts_optimize_output(tmp_path):
    f = tmp_path / "optimize_2035.json"
    _fake_optimize(f)
    sol = load_solution(f)
    assert sol["tli_epoch_tdb"] == solutions()["2035"]["tli_epoch_tdb"]


def test_load_solution_rejects_garbage(tmp_path):
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"window": "2043"}))
    with pytest.raises(ValueError):
        load_solution(f)


def test_trust_levels_follow_the_evidence(tmp_path):
    run, gm = tmp_path / "runs", tmp_path / "gmat_runs"
    run.mkdir()
    assert gather("2035", run, gm)["trust_level"] is None
    _fake_survey(run / "w421_2035.npz")
    assert gather("2035", run, gm)["trust_level"] == "T1"
    _fake_optimize(run / "optimize_2035.json", t2_ok=False)
    assert gather("2035", run, gm)["trust_level"] == "T1"      # failed T2 check stays a lead
    r = _fake_optimize(run / "optimize_2035.json", t2_ok=True)
    assert gather("2035", run, gm)["trust_level"] == "T2"
    (gm / "2035").mkdir(parents=True)
    chk = {"passed": True, "gates": {"departure_dv": True}, "correction_ms": 2.6, "mars_alt_km": 312.0,
           "departure_dv_ms_engine": round(r["solution_for_gmat"]["departure_dv_kms"] * 1000, 3)}
    (gm / "2035" / "check.json").write_text(json.dumps(chk))
    assert gather("2035", run, gm)["trust_level"] == "T3"
    chk["departure_dv_ms_engine"] += 5.0                        # GMAT checked a different trajectory
    (gm / "2035" / "check.json").write_text(json.dumps(chk))
    assert gather("2035", run, gm)["trust_level"] == "T2"


def test_card_and_kit(tmp_path):
    run = tmp_path / "runs"
    run.mkdir()
    _fake_survey(run / "w421_2035.npz")
    _fake_optimize(run / "optimize_2035.json")
    text = card(gather("2035", run, tmp_path / "none"))
    assert "T2" in text and "108 m/s" in text
    d = kit("2035", "Ada Lovelace", "Test School", rundir=run, gmatdir=tmp_path / "none", outdir=tmp_path / "pub")
    assert (d / "RESULT.md").read_text().startswith("# Lunar flyby versus direct launch in the 2035")
    meta = json.loads((d / "zenodo_metadata.json").read_text())["metadata"]
    assert meta["creators"][0]["name"] == "Ada Lovelace" and meta["license"] == "cc-by-4.0"
    sums = json.loads((d / "data" / "SHA256SUMS.json").read_text())
    assert "optimize_2035.json" in sums and "w421_2035.npz" in sums


def test_stationary_point_accepted_when_flag_is_false():
    import json
    from types import SimpleNamespace
    from sarin_engine.optimize import _converged
    res = SimpleNamespace(success=False, message="Positive directional derivative for linesearch")
    c = _converged(res, J_restart=np.float64(3.57050), J=np.float64(3.57052), label="flyby")  # optimiser returns numpy
    assert c["ok"]                                                                  # restart gains 0.02 m/s
    json.dumps(c)                                                                   # must be JSON-safe
    assert not _converged(res, J_restart=3.5600, J=3.5705, label="flyby")["ok"]     # restart gains 10.5 m/s
    assert _converged(SimpleNamespace(success=True, message="ok"), 3.57, 3.57, "direct")["ok"]


def test_numpy_values_always_save():
    import json
    from sarin_engine.optimize import _jsonable
    d = {"a": np.bool_(True), "b": np.float64(1.5), "c": np.arange(3)}
    assert json.loads(json.dumps(d, default=_jsonable)) == {"a": True, "b": 1.5, "c": [0, 1, 2]}
