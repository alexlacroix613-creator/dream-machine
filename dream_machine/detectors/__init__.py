"""Detector registry."""
from .memory_health import MemoryHealthDetector
from .broken_paths import BrokenPathsDetector

DETECTORS = [
    MemoryHealthDetector(),
    BrokenPathsDetector(),
]
