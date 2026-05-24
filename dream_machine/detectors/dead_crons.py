import re
import subprocess
from pathlib import Path
from .base import Finding

_SCRIPT_REF = re.compile(r"(?<![\w.~/:])(\/[\w.\-\/ ]+\.(?:sh|py|js|rb))")


def _default_sources(config: dict) -> list[tuple[str, str]]:
    """Yield (job_label, script_path) pairs from launchd plists and crontab. Best-effort."""
    pairs: list[tuple[str, str]] = []
    # launchd: ~/Library/LaunchAgents/*.plist
    la = Path.home() / "Library" / "LaunchAgents"
    if la.exists():
        for plist in la.glob("*.plist"):
            try:
                text = plist.read_text(errors="ignore")
            except OSError:
                continue
            for m in _SCRIPT_REF.findall(text):
                pairs.append((plist.stem, m))
    # crontab -l
    try:
        out = subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0:
            for i, line in enumerate(out.stdout.splitlines()):
                if line.strip().startswith("#") or not line.strip():
                    continue
                for m in _SCRIPT_REF.findall(line):
                    pairs.append((f"crontab:{i+1}", m))
    except (FileNotFoundError, subprocess.SubprocessError):
        pass
    return pairs


class DeadCronsDetector:
    name = "dead_crons"

    def __init__(self, sources=_default_sources):
        self._sources = sources

    def scan(self, config: dict) -> list[Finding]:
        findings: list[Finding] = []
        for label, script in self._sources(config):
            if not Path(script).expanduser().exists():
                findings.append(Finding(
                    detector=self.name,
                    severity="warn",
                    target=script,
                    message=f"scheduled job '{label}' points at a missing script: {script}",
                ))
        return findings
