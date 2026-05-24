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


def test_home_path_not_double_flagged(tmp_path, fake_home):
    doc = tmp_path / "CLAUDE.md"
    doc.write_text("use ~/definitely/missing/file.py for X")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    # exactly one finding for the single ~/ reference (no spurious /definitely/... twin)
    assert len(findings) == 1
    assert findings[0].target.startswith(str(fake_home))


def test_https_url_not_flagged(tmp_path, fake_home):
    doc = tmp_path / "CLAUDE.md"
    doc.write_text("see https://example.com/path/thing.json for details")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    assert findings == []


def test_flags_broken_relative_md_link(tmp_path, fake_home):
    doc = tmp_path / "NOTES.md"
    doc.write_text("[see](missing_ref.md)")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    assert any("missing_ref.md" in f.target for f in findings)


def test_space_truncated_path_not_flagged(tmp_path, fake_home):
    # The real dir has a space; the regex truncates the ref at the space.
    (tmp_path / "My Project").mkdir()
    doc = tmp_path / "CLAUDE.md"
    doc.write_text("see ~/My Project/notes.md for details")   # extract_paths yields '~/My'
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    # '~/My' must NOT be flagged, because '~/My Project' exists (space-truncation artifact)
    assert not any(f.target.endswith("/My") for f in findings)


def test_genuinely_missing_path_still_flagged(tmp_path, fake_home):
    doc = tmp_path / "CLAUDE.md"
    doc.write_text("see ~/totally/gone.md here")
    cfg = {"claude_md_paths": [str(doc)], "memory_dirs": []}
    findings = BrokenPathsDetector().scan(cfg)
    assert any("gone.md" in f.target for f in findings)   # true positive unaffected
