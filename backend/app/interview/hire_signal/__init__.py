"""Hire signal. Other modules import only from this package."""

from app.interview.hire_signal._compute import compute
from app.interview.hire_signal.contracts import BarResult, HireSignal, HireThresholds

__all__ = ["BarResult", "HireSignal", "HireThresholds", "compute"]
