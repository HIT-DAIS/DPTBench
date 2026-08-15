"""Create a deterministic, non-sensitive dataset for command-line smoke tests."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--trajectories", type=int, default=10)
    parser.add_argument("--points", type=int, default=6)
    args = parser.parse_args()

    rows = []
    for trajectory_id in range(args.trajectories):
        for step in range(args.points):
            rows.append(
                {
                    "traj_id": trajectory_id,
                    "timestamp": step,
                    "lon": 116.20 + trajectory_id * 0.015 + step * 0.004,
                    "lat": 39.75 + trajectory_id * 0.012 + step * 0.003,
                }
            )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False)
    print(f"wrote {len(rows)} points in {args.trajectories} trajectories to {output}")


if __name__ == "__main__":
    main()
