from pathlib import Path
from dream_machine.detectors.broken_paths import BrokenPathsDetector, extract_paths


def test_extract_paths_finds_home_and_markdown_links():
    text = "see ~/foo/bar.py and [link](other_file.md) and /tmp/x.txt"
    paths = extract_paths(text)
    assert "~/foo/bar.py" in paths
    assert "other_file.md" in paths
    assert "/tmp/x.txt" in paths


def test_flags_missing_home_path(tmp_path, fake_home):
    doc = tmp_path / "CLAUDE.md"
    doc.write_text("use ~/definitely/missing/file.py for X")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    assert any("missing/file.py" in f.target for f in findings)
    assert findings[0].severity == "warn"


def test_existing_path_not_flagged(tmp_path, fake_home):
    real = tmp_path / "real.py"
    real.write_text("ok")
    doc = tmp_path / "CLAUDE.md"
    doc.write_text(f"use {real} for X")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    assert findings == []


def test_detector_registered():
    from dream_machine.detectors import DETECTORS
    assert any(isinstance(d, BrokenPathsDetector) for d in DETECTORS)
