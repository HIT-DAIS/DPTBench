"""Train MTNet for one tiny epoch and generate a small token release."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dp_traj_bench.generators.mtnet.genmodel_wrapper import MTNetGenModel
from dp_traj_bench.privacy.methods import load_attack_trajectories


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--data", required=True,
        help="public demo CSV with a tok column, or MTNet native trajs_demo.csv",
    )
    parser.add_argument("--limit", type=int, default=4)
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--no-dp", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    repo = root / "dp_traj_bench/third_party/mtnet/MTNet"
    trajectories = load_attack_trajectories("mtnet", args.data, limit=args.limit)
    if len(trajectories) < 2:
        raise ValueError("MTNet smoke test requires at least two trajectories")

    model = MTNetGenModel(
        repo_dir=str(repo),
        base_static_dir=str(repo / "data"),
        city="demo",
        seed=7,
        keep_workdir=False,
        verbose=True,
        dp_enabled=not args.no_dp,
        dp_noise_multiplier=1.1,
        dp_max_grad_norm=1.0,
        dp_delta=1e-5,
        mtnet_batch_size=2,
        mtnet_epochs=1,
        timeout_sec=args.timeout,
    )
    started = time.monotonic()
    model.fit(trajectories)
    generated = model.generate_samples(args.samples)
    elapsed = time.monotonic() - started
    if len(generated) != args.samples or any(frame.empty for frame in generated):
        raise RuntimeError("MTNet did not return the requested trajectories")
    print(
        f"PASS method=mtnet dp={not args.no_dp} trajectories={len(generated)} "
        f"points={sum(len(frame) for frame in generated)} elapsed={elapsed:.2f}s"
    )


if __name__ == "__main__":
    main()
