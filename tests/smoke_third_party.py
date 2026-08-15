"""Small real-generation smoke test for the bundled trajectory backends."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def make_tiny_data(trajectory_count: int = 8, point_count: int = 6) -> pd.DataFrame:
    rows = []
    for trajectory_id in range(trajectory_count):
        for step in range(point_count):
            rows.append(
                {
                    "user_id": trajectory_id,
                    "timestamp": step,
                    "lon": 116.20 + trajectory_id * 0.015 + step * 0.004,
                    "lat": 39.75 + trajectory_id * 0.012 + step * 0.003,
                }
            )
    return pd.DataFrame(rows)


def build_adapter(method: str, timeout: int):
    if method in {"adatrace", "sprt"}:
        from dp_traj_bench.generators.adatrace.adapter import AdaTraceAdapter

        return AdaTraceAdapter(
            {
                "epsilon": 1.0,
                "seed": 7,
                "cell_count": 3,
                "stable_mode": True,
                "attacks_on": False,
                "select_with_replacement": False,
                "dataset_name": f"{method}_open_source_smoke",
            }
        )

    from dp_traj_bench.generators.privtrace.adapter import PrivTraceAdapter

    return PrivTraceAdapter(
        {
            "epsilon": 1.0,
            "seed": 7,
            "dataset_name": "open_source_smoke",
            "timeout_sec": timeout,
            "select_with_replacement": False,
            "level1_initial_parameter": 10.0,
            "level1_divide_threshold": 2,
            "level2_initial_parameter": 4.0,
            "level2_divide_threshold": 1,
            "trajectory_number_to_generate": 1,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=("privtrace", "adatrace", "sprt"), required=True)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    adapter = build_adapter(args.method, args.timeout)
    started = time.monotonic()
    adapter.fit(make_tiny_data())
    generated = adapter.sample(4)
    elapsed = time.monotonic() - started

    required = {"traj_id", "timestamp", "lon", "lat"}
    if generated.empty or not required.issubset(generated.columns):
        raise RuntimeError(f"{args.method} returned no valid trajectories")
    if generated[["lon", "lat"]].isna().any().any():
        raise RuntimeError(f"{args.method} returned missing coordinates")

    print(
        f"PASS method={args.method} trajectories={generated['traj_id'].nunique()} "
        f"points={len(generated)} elapsed={elapsed:.2f}s"
    )


if __name__ == "__main__":
    main()
