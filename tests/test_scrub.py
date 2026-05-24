from pathlib import Path
import subprocess
from dream_machine.scrub import scan_for_leaks, main


def test_detects_builtin_email(tmp_path):
    (tmp_path / "a.md").write_text("contact me at someone@example.com")
    hits = scan_for_leaks(tmp_path, banned_tokens=[])
    assert any("a.md" in h["file"] for h in hits)
    assert any(h["kind"] == "email" for h in hits)


def test_detects_user_token_case_insensitive(tmp_path):
    (tmp_path / "b.py").write_text("path = '/data/SiEmPrE/x'")
    hits = scan_for_leaks(tmp_path, banned_tokens=["siempre"])
    assert any(h["kind"] == "banned_token" for h in hits)


def test_detects_users_home_path(tmp_path):
    (tmp_path / "c.sh").write_text("cd /Users/somebody/secret")
    hits = scan_for_leaks(tmp_path, banned_tokens=[])
    assert any(h["kind"] == "home_path" for h in hits)


def test_clean_tree_returns_no_hits(tmp_path):
    (tmp_path / "d.py").write_text("x = 1  # uses ~/.dream-machine.json")
    hits = scan_for_leaks(tmp_path, banned_tokens=["siempre"])
    assert hits == []


def test_tests_dir_is_skipped(tmp_path):
    # test fixtures intentionally hold leak-shaped strings; they must not self-trip.
    t = tmp_path / "tests"
    t.mkdir()
    (t / "test_x.py").write_text("email = 'a@b.com'  # fixture")
    hits = scan_for_leaks(tmp_path, banned_tokens=[])
    assert hits == []


def test_cli_scans_only_tracked_files(tmp_path, fake_home, capsys):
    # A git repo with one tracked clean file and one UNTRACKED file holding a leak.
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "clean.py").write_text("x = 1  # ~/.dream-machine.json\n")
    (tmp_path / "leak.md").write_text("reach me at someone@example.com")
    subprocess.run(["git", "add", "clean.py"], cwd=tmp_path, check=True)
    # the leak IS detectable by a raw tree walk ...
    assert any(h["kind"] == "email" for h in scan_for_leaks(tmp_path, []))
    # ... but the CLI scans only tracked files, so it passes (exit 0) and never reports it.
    rc = main(["dream", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "someone@example.com" not in out
    assert "PASSED" in out
