"""Detector registry."""
from .memory_health import MemoryHealthDetector
from .broken_paths import BrokenPathsDetector
from .dead_crons import DeadCronsDetector

DETECTORS = [
    MemoryHealthDetector(),
    BrokenPathsDetector(),
    DeadCronsDetector(),
]
