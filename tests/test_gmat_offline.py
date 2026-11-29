from sarin_engine.gmat import solutions, write_script, check, bplane_radius


def test_script_contains_state_and_target(tmp_path):
    sol = solutions()["2035"]
    p = write_script(sol, tmp_path / "s.script")
    t = p.read_text()
    assert "25 Jun 2035 08:01:37.401" in t
    assert repr(sol["state_eme2000_km_kms"][0]) in t
    assert abs(bplane_radius(sol["arrival_vinf_kms"])  - 7590) < 10  # matches the hand-written 2035 script


def test_check_parses_a_report(tmp_path):
    sol = solutions()["2035"]
    rep = tmp_path / "r.txt"
    rep.write_text(
        "25 Jun 2035 08:01:37.401   200.0   28.50   3570.5   7.742\n"
        "26 Jun 2035 13:53:03.019   123.69   1861.09   9.80\n"
        "29 Jun 2035 13:53:03.019   1.2e6   9.93\n"
        "05 Jan 2036 05:50:00.000   312.0   3701.5   4.1   2.6\n")
    c = check(sol, rep)
    assert c.passed, c.gates
