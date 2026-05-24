from dream_machine import cli


def test_scrub_clean_dir_returns_zero(tmp_path, fake_home):
    (tmp_path / "ok.py").write_text("x = 1\n")
    assert cli.main(["dream", "scrub", str(tmp_path)]) == 0


def test_unknown_command_returns_two(capsys):
    assert cli.main(["dream", "bogus"]) == 2
    assert "usage" in capsys.readouterr().err


def test_run_dispatches_and_prints_summary(monkeypatch, capsys):
    called = {}
    def fake_run():
        called["ran"] = True
        return {"findings": [], "report_path": "/tmp/r.md"}
    monkeypatch.setattr("dream_machine.runner.run", fake_run)
    assert cli.main(["dream", "run"]) == 0
    assert called.get("ran") is True
    assert "0 finding(s)" in capsys.readouterr().out
