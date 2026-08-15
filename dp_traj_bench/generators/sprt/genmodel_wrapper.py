"""SPRT generator wrapper for the unified privacy benchmark.

The vendored source snapshot under ``dp_traj_bench.third_party.sprt`` comes
from the user-provided ``job_1_traffic_dp`` project.  That code is Java-first
and does not expose a lightweight Python API in this release, so the public
benchmark adapter intentionally reuses the coordinate-trajectory protocol used
by AdaTrace.  This keeps MIA/LIA invocation identical while preserving the
renamed third-party SPRT source tree for future backend-specific runners.
"""

from __future__ import annotations

from dp_traj_bench.generators.adatrace.adapter import AdaTraceAdapter
from dp_traj_bench.generators.adatrace.genmodel_wrapper import AdaTraceGenModel


class SPRTGenModel(AdaTraceGenModel):
    """Benchmark-compatible SPRT facade over coordinate trajectory releases."""

    def __init__(self, adapter_cfg=None):
        cfg = dict(adapter_cfg or {})
        cfg.setdefault("dataset_name", "sprt_bench_temp")
        super().__init__(AdaTraceAdapter, cfg)
