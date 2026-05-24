from datetime import datetime, timezone
from pathlib import Path
from .detectors.base import Finding, SEVERITIES


def build_report(findings: list[Finding]) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# dream-machine report", f"_generated {ts}_", ""]
    if not findings:
        lines.append("No issues found. Stack is coherent.")
        return "\n".join(lines)
    lines.append(f"**{len(findings)}** finding(s).")
    lines.append("")
    order = {"critical": 0, "warn": 1, "info": 2}
    for sev in sorted({f.severity for f in findings}, key=lambda s: order.get(s, 9)):
        group = [f for f in findings if f.severity == sev]
        lines.append(f"## {sev} ({len(group)})")
        for f in group:
            lines.append(f"- **{f.detector}** — `{f.target}`: {f.message}")
        lines.append("")
    return "\n".join(lines)


def write_report(text: str, report_dir: Path) -> Path:
    report_dir = Path(report_dir).expanduser()
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    out = report_dir / f"{stamp}.dream-report.md"
    out.write_text(text)
    return out
