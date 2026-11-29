from sarin_engine import config


def test_runs_without_keys(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ADS_DEV_KEY", raising=False)
    s = config.settings()
    assert not s.agents_enabled and not s.literature_enabled


def test_doctor_never_prints_key(monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-SECRET-123")
    from sarin_engine.cli import main
    main(["doctor"])
    assert "SECRET" not in capsys.readouterr().out
