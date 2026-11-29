import os

import pytest

gmat_run = pytest.importorskip("gmat_run")
pytestmark = pytest.mark.integration


@pytest.mark.skipif(not os.environ.get("GMAT_ROOT"), reason="GMAT_ROOT not set")
def test_2035_passes_all_gates_in_gmat(tmp_path):
    from sarin_engine.gmat import verify
    c = verify("2035", tmp_path)
    assert c.passed, c
