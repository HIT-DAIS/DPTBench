#!/usr/bin/env python3
"""Run the small public MIA/LIA matrix through the unified CLI."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
METHODS = ("adatrace", "privtrace", "mtnet", "puts", "sprt")
ATTACKS = ("mia", "lia")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("all", *METHODS), default="all")
    parser.add_argument("--attack", choices=("all", *ATTACKS), default="all")
    parser.add_argument("--output-dir", default="outputs/demo_matrix")
    args = parser.parse_args()
    methods = METHODS if args.method == "all" else (args.method,)
    attacks = ATTACKS if args.attack == "all" else (args.attack,)
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    for method in methods:
        for attack in attacks:
            command = [
                sys.executable, "-m", "dp_traj_bench.commands.privacy_attack",
                "--attack", attack, "--method", method, "--demo-preset",
                "--data", str(ROOT / "data/demo_trajectories.csv"),
                "--output", str(output_dir / f"{method}_{attack}.json"),
            ]
            print(f"[demo-matrix] {method}/{attack}", flush=True)
            subprocess.run(command, cwd=ROOT, check=True)
    print(f"Completed {len(methods) * len(attacks)} runs in {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
