import numpy as np
from sarin_engine.cli import summarise
from sarin_engine.core import dv_leo


def test_summarise_reports_saving(tmp_path):
    p = tmp_path / "w.npz"
    np.savez(p, C3d=np.array([10.0, 11.0]), D=np.array([0.0, 0.5]), TF=np.array([1.0]), best=np.array([[float(dv_leo(8.0))]]))
    out = summarise(str(p), "2099")
    assert "C3 10.00" in out and "C3  8.00" in out and "saves about" in out


def test_summarise_reports_no_help(tmp_path):
    p = tmp_path / "w.npz"
    np.savez(p, C3d=np.array([8.0]), D=np.array([0.0]), TF=np.array([1.0]), best=np.array([[float(dv_leo(9.0))]]))
    assert "does not help" in summarise(str(p), "2099")
