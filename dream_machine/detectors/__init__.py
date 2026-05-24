"""Detector registry."""
from .memory_health import MemoryHealthDetector

DETECTORS = [
    MemoryHealthDetector(),
]
