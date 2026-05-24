from pathlib import Path
from dream_machine.detectors.dead_crons import DeadCronsDetector


def test_flags_job_with_missing_script(tmp_path):
    missing = tmp_path / "gone.sh"
    def fake_sources(config):
        return [("com.example.job", str(missing))]
    findings = DeadCronsDetector(sources=fake_sources).scan({})
    assert len(findings) == 1
    assert findings[0].severity == "warn"
    assert "com.example.job" in findings[0].message


def test_no_flag_when_script_exists(tmp_path):
    present = tmp_path / "here.sh"
    present.write_text("#!/bin/bash\n")
    def fake_sources(config):
        return [("com.example.job", str(present))]
    findings = DeadCronsDetector(sources=fake_sources).scan({})
    assert findings == []


def test_detector_registered():
    from dream_machine.detectors import DETECTORS
    assert any(isinstance(d, DeadCronsDetector) for d in DETECTORS)
