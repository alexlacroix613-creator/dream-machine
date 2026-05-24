from pathlib import Path
from dream_machine.runner import run
from dream_machine.detectors.base import Finding


class _Fake:
    name = "fake"
    def __init__(self, findings):
        self._f = findings
    def scan(self, config):
        return self._f


def test_run_collects_findings_and_writes_report(tmp_path):
    cfg = {
        "report_dir": str(tmp_path / "reports"),
        "audit_log": str(tmp_path / "audit.jsonl"),
    }
    fakes = [_Fake([Finding("fake", "warn", "x", "msg")])]
    result = run(cfg, detectors=fakes)
    assert len(result["findings"]) == 1
    assert Path(result["report_path"]).exists()
    assert Path(cfg["audit_log"]).exists()


def test_run_clean_writes_no_issues_report(tmp_path):
    cfg = {"report_dir": str(tmp_path / "r"), "audit_log": str(tmp_path / "a.jsonl")}
    result = run(cfg, detectors=[_Fake([])])
    assert result["findings"] == []
    assert "no issues" in Path(result["report_path"]).read_text().lower()
