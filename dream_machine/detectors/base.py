from dataclasses import dataclass, asdict, field
from typing import Protocol


SEVERITIES = ("info", "warn", "critical")


@dataclass
class Finding:
    detector: str
    severity: str           # one of SEVERITIES
    target: str             # file/path/job the finding is about
    message: str            # human-readable description
    fixable: bool = False   # Phase 1 detectors set this False; Phase 2 fixers consume it
    proposed_fix: str | None = None

    def __post_init__(self):
        if self.severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}")

    def to_dict(self) -> dict:
        return asdict(self)


class Detector(Protocol):
    name: str

    def scan(self, config: dict) -> list[Finding]:
        ...
