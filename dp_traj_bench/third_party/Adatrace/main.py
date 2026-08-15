from __future__ import annotations

import argparse

from Adatrace.config import AdaTraceConfig, CompatConfig
from Adatrace.generator import AdaTraceGenerator
from Adatrace.io_utils import read_trajectories, write_trajectories


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, required=True, help="Input .dat trajectory file")
    parser.add_argument("--epsilon", type=float, default=0.1, help="Total privacy budget")
    parser.add_argument("--iterations", type=int, default=1, help="Number of synthetic runs")
    parser.add_argument("--seed", type=int, default=2025)
    parser.add_argument("--attacks_on", action="store_true")
    parser.add_argument("--cell_count", type=int, default=6)

    parser.add_argument("--stable_mode", action="store_true", help="Use repaired behavior instead of strict source-compat mode")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    compat = CompatConfig(
        strict_cell_division=not args.stable_mode,
        strict_cell_sampling=not args.stable_mode,
        strict_boundary_fallback=True,
        strict_singleton_fix=True,
        strict_query_degenerate_segment=not args.stable_mode,
        strict_trip_zero_sum=not args.stable_mode,
    )

    config = AdaTraceConfig(
        total_epsilon=args.epsilon,
        attacks_on=args.attacks_on,
        interp=True,
        cell_count=args.cell_count,
        budget_weights=(0.05, 0.35, 0.50, 0.10),
        seed=args.seed,
        compat=compat,
    )

    originalDatabase = read_trajectories(args.input)

    for i in range(args.iterations):
        generator = AdaTraceGenerator(config)
        syntheticDatabase = generator.fit_generate(originalDatabase)
        outputFileName = f"{args.input}-eps{args.epsilon}-iteration{i}.dat"
        write_trajectories(syntheticDatabase, outputFileName)
        print(f"Done! Wrote trajectories to file: {outputFileName}")


if __name__ == "__main__":
    main()