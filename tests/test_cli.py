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


def test_init_writes_config_when_absent(tmp_path, fake_home):
    import json
    from dream_machine.config import CONFIG_FILENAME
    assert cli.main(["dream", "init"]) == 0
    cfg_file = tmp_path / CONFIG_FILENAME  # fake_home sets HOME=tmp_path
    assert cfg_file.exists()
    assert "memory_dirs" in json.loads(cfg_file.read_text())
    assert "REPLACE_WITH_YOUR_USERNAME" in cfg_file.read_text()


def test_init_does_not_overwrite_existing(tmp_path, fake_home):
    from dream_machine.config import CONFIG_FILENAME
    cfg_file = tmp_path / CONFIG_FILENAME
    cfg_file.write_text('{"custom": true}')
    assert cli.main(["dream", "init"]) == 0
    assert "custom" in cfg_file.read_text()  # left untouched


def test_fix_dry_run_returns_zero_on_empty_home(fake_home, capsys):
    # fake_home has no memory files, so no findings -> nothing to do, dry-run by default.
    assert cli.main(["dream", "fix"]) == 0
    assert "dry-run" in capsys.readouterr().out


def test_fix_apply_on_empty_home_returns_zero(fake_home):
    assert cli.main(["dream", "fix", "--apply"]) == 0
