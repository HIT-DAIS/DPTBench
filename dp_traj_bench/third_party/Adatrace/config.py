from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple, Optional


@dataclass
class CompatConfig:
    """
    严格源码兼容开关。
    True 更接近 Java 原实现。
    False 更稳定、更适合后续实验。
    """
    strict_cell_division: bool = True
    strict_cell_sampling: bool = True
    strict_boundary_fallback: bool = True
    strict_singleton_fix: bool = True
    strict_query_degenerate_segment: bool = True
    strict_trip_zero_sum: bool = True


@dataclass
class AdaTraceConfig:
    total_epsilon: float = 0.1
    attacks_on: bool = False
    interp: bool = True
    cell_count: int = 6
    budget_weights: Tuple[float, float, float, float] = (0.05, 0.35, 0.50, 0.10)
    seed: Optional[int] = 2025
    compat: CompatConfig = field(default_factory=CompatConfig)