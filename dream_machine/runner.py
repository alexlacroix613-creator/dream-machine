from pathlib import Path
from .config import load_config, DEFAULTS
from .report import build_report, write_report
from .safety import AuditLog
from .detectors import DETECTORS


def run(config: dict | None = None, detectors=None) -> dict:
    """Run all detectors (detect-only in Phase 1), write a report, return a summary."""
    cfg = config if config is not None else load_config()
    detectors = detectors if detectors is not None else DETECTORS
    audit = AuditLog(Path(cfg.get("audit_log", DEFAULTS["audit_log"])).expanduser())

    findings = []
    for det in detectors:
        found = det.scan(cfg)
        findings.extend(found)
        audit.record("scan", det.name, f"{len(found)} finding(s)")

    text = build_report(findings)
    report_path = write_report(text, cfg.get("report_dir", DEFAULTS["report_dir"]))
    audit.record("report", str(report_path), f"{len(findings)} total")
    return {"findings": findings, "report_path": str(report_path)}
