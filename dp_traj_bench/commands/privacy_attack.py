"""Run MIA or LIA against any configured trajectory generator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dp_traj_bench.privacy.benchmark import LIAConfig, MIAConfig, run_lia_benchmark, run_mia_benchmark
from dp_traj_bench.privacy.methods import METHODS, build_method_factory, load_attack_trajectories, parse_method_config


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attack", choices=("mia", "lia"), required=True)
    parser.add_argument("--method", choices=METHODS, required=True)
    parser.add_argument("--data", required=True, help="CSV path, or PUTS dataset directory")
    parser.add_argument("--output", required=True, help="Result JSON path")
    parser.add_argument("--epsilon", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--target-index", type=int, default=0)
    parser.add_argument("--train-size", type=int, default=8)
    parser.add_argument("--synthetic-size", type=int, default=8)
    parser.add_argument("--trials", type=int, default=2)
    parser.add_argument("--grid-size", type=int, default=4)
    parser.add_argument("--estimators", type=int, default=20)
    parser.add_argument("--shadow-models", type=int, default=1, help="MIA only")
    parser.add_argument(
        "--mia-method", default="shadow-rf",
        help="registered MIA attacker name (default: shadow-rf)",
    )
    parser.add_argument("--mia-threshold", type=float, default=0.5, help="MIA score threshold")
    parser.add_argument(
        "--mia-config", help="inline JSON object passed to the registered MIA factory",
    )
    parser.add_argument(
        "--feature-set",
        choices=("release-grid", "trajectory-target"), default="release-grid",
        help="MIA feature extractor",
    )
    parser.add_argument("--top-k-cells", type=int, default=20, help="trajectory-target features")
    parser.add_argument("--time-bins", type=int, default=24, help="trajectory-target features")
    parser.add_argument(
        "--time-mode", choices=("off", "auto", "ref"), default="off",
        help="trajectory-target temporal features",
    )
    parser.add_argument(
        "--bigram-topk", type=int, default=50,
        help="trajectory-target transition features; 0 disables",
    )
    parser.add_argument("--no-knn", action="store_true", help="disable trajectory-target KNN features")
    parser.add_argument("--knn-max-trajs", type=int, default=200, help="trajectory-target features")
    parser.add_argument("--target-topk-sim", type=int, default=5, help="target similarity features")
    parser.add_argument("--support-topk", type=int, default=5, help="LIA release-support neighbors")
    parser.add_argument("--prefix-len", type=int, default=3, help="LIA only")
    parser.add_argument("--no-linkage", action="store_true", help="LIA: disable exact prefix linkage")
    parser.add_argument("--method-config", help="Inline JSON object or JSON file path")
    parser.add_argument(
        "--demo-preset", action="store_true",
        help="apply fast, deterministic backend settings for data/demo_trajectories.csv",
    )
    return parser


def run_from_args(args):
    trajectories = load_attack_trajectories(args.method, args.data, args.limit)
    if len(trajectories) < 3:
        raise ValueError("At least three trajectories are required")
    if not 0 <= args.target_index < len(trajectories):
        raise IndexError(f"target-index must be within [0, {len(trajectories) - 1}]")
    target = trajectories[args.target_index]
    pool = [trajectory for i, trajectory in enumerate(trajectories) if i != args.target_index]
    method_config = parse_method_config(args.method_config)
    data_path = Path(args.data).resolve()
    if args.demo_preset:
        # PrivTrace's grid construction has high fixed cost on tiny, regular
        # data at epsilon=1. Keep the public smoke path bounded and explicit.
        if args.method == "privtrace":
            args.epsilon = 10.0
            args.train_size = 10
            args.synthetic_size = 2
        elif args.method == "mtnet":
            args.train_size = 4
            args.synthetic_size = 2
        elif args.method == "puts":
            args.train_size = 8
            args.synthetic_size = 2
        presets = {
            "adatrace": {
                "cell_count": 3, "stable_mode": True, "attacks_on": False,
                "select_with_replacement": False,
            },
            "sprt": {
                "cell_count": 3, "stable_mode": True, "attacks_on": False,
                "select_with_replacement": False,
                "dataset_name": "sprt_open_source_demo",
            },
            "privtrace": {
                "dataset_name": "open_source_demo", "timeout_sec": 120,
                "select_with_replacement": False,
                "level1_initial_parameter": 10.0,
                "level1_divide_threshold": 2,
                "level2_initial_parameter": 4.0,
                "level2_divide_threshold": 1,
                "trajectory_number_to_generate": 1,
            },
            "mtnet": {
                "city": "demo", "dp_enabled": False, "mtnet_batch_size": 2,
                "mtnet_epochs": 1, "timeout_sec": 300, "verbose": False,
            },
            "puts": {
                "dataset": "Demo", "static_dataset": "Demo",
                "main_dataset": "Ucar", "regioncount": 1,
                "timeout_sec": 120, "verbose": False,
            },
        }
        for key, value in presets.get(args.method, {}).items():
            method_config.setdefault(key, value)
    if args.method == "puts":
        method_config.setdefault("dataset", data_path.name)
    factory = build_method_factory(args.method, args.epsilon, args.seed, method_config)
    common = dict(
        train_size=args.train_size, synthetic_size=args.synthetic_size,
        evaluation_trials=args.trials, grid_size=(args.grid_size, args.grid_size),
        n_estimators=args.estimators, seed=args.seed,
    )
    if args.attack == "mia":
        result = run_mia_benchmark(
            pool, target, factory,
            MIAConfig(
                shadow_models=args.shadow_models,
                feature_set=args.feature_set,
                top_k_cells=args.top_k_cells,
                time_bins=args.time_bins,
                time_mode=args.time_mode,
                enable_bigram=args.bigram_topk > 0,
                bigram_topk=args.bigram_topk,
                enable_knn=not args.no_knn,
                knn_max_trajs=args.knn_max_trajs,
                target_topk_sim=args.target_topk_sim,
                attack_method=args.mia_method,
                attack_threshold=args.mia_threshold,
                attack_params=parse_method_config(args.mia_config),
                **common,
            ),
        )
    else:
        result = run_lia_benchmark(
            pool, target, factory,
            LIAConfig(
                prefix_len=args.prefix_len,
                attempt_linkage=not args.no_linkage,
                support_topk=args.support_topk,
                **common,
            ),
        )
    result.update(
        method=args.method, epsilon=args.epsilon, data=str(data_path),
        target_index=args.target_index,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main():
    result = run_from_args(build_parser().parse_args())
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
