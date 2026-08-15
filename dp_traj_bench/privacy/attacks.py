"""Compatibility dispatchers for privacy benchmarks.

An MIA cannot be estimated from one already-generated release alone. A valid
call must provide a fresh generator factory so IN/OUT training worlds can be
constructed. This module deliberately fails instead of returning a random or
otherwise misleading score.
"""

from __future__ import annotations

from .benchmark import LIAConfig, MIAConfig, prepare_trajectories, run_lia_benchmark, run_mia_benchmark


def _inputs(real_df, params, attack_name):
    gen_ctor = params.get("gen_ctor")
    target = params.get("target")
    if gen_ctor is None or target is None:
        raise ValueError(
            f"{attack_name} requires params['gen_ctor'] and params['target']; "
            "a fixed real/synthetic pair is insufficient for a valid attack game"
        )
    trajectories = params.get("trajectories") or prepare_trajectories(real_df)
    return trajectories, target, gen_ctor


def run_mia(real_df, synth_df=None, params=None):
    params = params or {}
    trajectories, target, gen_ctor = _inputs(real_df, params, "MIA")
    config = params.get("config", MIAConfig())
    if isinstance(config, dict):
        config = MIAConfig(**config)
    return run_mia_benchmark(trajectories, target, gen_ctor, config)


def run_lia(real_df, synth_df=None, params=None):
    params = params or {}
    trajectories, target, gen_ctor = _inputs(real_df, params, "LIA")
    config = params.get("config", LIAConfig())
    if isinstance(config, dict):
        config = LIAConfig(**config)
    return run_lia_benchmark(trajectories, target, gen_ctor, config)
