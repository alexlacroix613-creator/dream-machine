from pathlib import Path
from dream_machine.detectors.memory_health import MemoryHealthDetector


def _cfg(tmp_path, max_bytes=24000):
    return {
        "memory_dirs": [str(tmp_path / "mem")],
        "memory_max_bytes": max_bytes,
    }


def test_flags_over_cap_memory(tmp_path):
    mem = tmp_path / "mem"
    mem.mkdir()
    (mem / "MEMORY.md").write_text("x" * 30000)
    findings = MemoryHealthDetector().scan(_cfg(tmp_path))
    assert len(findings) == 1
    assert findings[0].severity == "critical"
    assert "MEMORY.md" in findings[0].target


def test_no_finding_when_under_cap(tmp_path):
    mem = tmp_path / "mem"
    mem.mkdir()
    (mem / "MEMORY.md").write_text("x" * 1000)
    findings = MemoryHealthDetector().scan(_cfg(tmp_path))
    assert findings == []


def test_missing_memory_dir_is_silent(tmp_path):
    findings = MemoryHealthDetector().scan(_cfg(tmp_path))
    assert findings == []
