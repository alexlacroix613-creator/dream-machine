import glob
from pathlib import Path
from .base import Finding


class MemoryHealthDetector:
    name = "memory_health"

    def scan(self, config: dict) -> list[Finding]:
        findings: list[Finding] = []
        max_bytes = int(config.get("memory_max_bytes", 24000))
        for pattern in config.get("memory_dirs", []):
            expanded = Path(pattern).expanduser()
            for d in glob.glob(str(expanded)):
                mem_file = Path(d) / "MEMORY.md"
                if not mem_file.exists():
                    continue
                size = mem_file.stat().st_size
                if size > max_bytes:
                    findings.append(Finding(
                        detector=self.name,
                        severity="critical",
                        target=str(mem_file),
                        message=(f"MEMORY.md is {size} bytes (cap {max_bytes}); "
                                 "entries past the cap are silently dropped from context."),
                    ))
        return findings
