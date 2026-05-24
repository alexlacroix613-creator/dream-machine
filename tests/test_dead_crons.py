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


def test_script_ref_ignores_relative_and_url_refs():
    from dream_machine.detectors.dead_crons import _SCRIPT_REF
    # genuine absolute paths and space-containing paths are still extracted
    assert _SCRIPT_REF.findall("0 * * * * /opt/jobs/nightly.py") == ["/opt/jobs/nightly.py"]
    assert _SCRIPT_REF.findall("/Users/x/Library/Application Support/run.sh") == [
        "/Users/x/Library/Application Support/run.sh"
    ]
    # home-relative, dot-relative, and URL refs must NOT yield bogus matches
    assert _SCRIPT_REF.findall("~/bin/job.sh") == []
    assert _SCRIPT_REF.findall("cd /app && ./run.sh") == []
    assert _SCRIPT_REF.findall("see https://host.com/a/b.js") == []
