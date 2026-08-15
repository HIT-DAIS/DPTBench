from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def clamp_nonnegative(x: float) -> float:
    return x if x >= 0.0 else 0.0


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    if abs(denominator) < 1e-12:
        return default
    return numerator / denominator


def almost_zero(x: float, eps: float = 1e-12) -> bool:
    return abs(x) < eps