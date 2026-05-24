from pathlib import Path
from dream_machine.detectors.base import Finding
from dream_machine.report import build_report, write_report


def _findings():
    return [
        Finding("memory_health", "critical", "MEMORY.md", "over cap"),
        Finding("broken_paths", "warn", "/x/y.md", "missing ref"),
    ]


def test_build_report_groups_and_counts():
    text = build_report(_findings())
    assert "# dream-machine report" in text
    assert "critical" in text
    assert "warn" in text
    assert "MEMORY.md" in text
    assert "**2** finding(s)." in text  # total count appears (not just any "2")


def test_build_report_handles_empty():
    text = build_report([])
    assert "no issues" in text.lower()


def test_write_report_creates_dated_file(tmp_path):
    out = write_report("hello", tmp_path)
    assert out.exists()
    assert out.read_text() == "hello"
    assert out.suffix == ".md"
