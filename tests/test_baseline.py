from sarin_engine.baseline import check_against_handbook


def test_direct_minima_match_nasa_handbook():
    """Gate: the engine must reproduce NASA/TM-2010-216764 direct-launch minima within 0.15 km^2/s^2."""
    rows = check_against_handbook(0.15)
    assert rows and all(r["pass"] for r in rows), rows
