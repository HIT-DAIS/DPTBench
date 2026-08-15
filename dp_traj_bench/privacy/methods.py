"""Generator factories and data loaders used by the unified attack CLI."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

from dp_traj_bench.core.schema import Schema
from dp_traj_bench.io.mtnet_seq import load_mtnet_trajs_csv


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
THIRD_PARTY = PACKAGE_ROOT / "third_party"
METHODS = ("privtrace", "adatrace", "mtnet", "puts", "sprt")
BUNDLED_METHODS = ("privtrace", "adatrace", "mtnet", "puts", "sprt")


def parse_method_config(value: str | None) -> dict:
    """Parse either an inline JSON object or the path to a JSON file."""
    if not value:
        return {}
    stripped = value.lstrip()
    if stripped.startswith("{"):
        raw = value
    else:
        candidate = Path(value)
        raw = candidate.read_text(encoding="utf-8") if candidate.is_file() else value
    config = json.loads(raw)
    if not isinstance(config, dict):
        raise ValueError("Method config must be a JSON object")
    return config


def _token_attack_view(trajectory: pd.DataFrame) -> pd.DataFrame:
    """Retain MTNet tokens and expose them through the canonical attack schema."""
    result = trajectory.copy()
    result["tok"] = pd.to_numeric(result["tok"], errors="raise").astype(int)
    result["timestamp"] = result.get("pos", pd.Series(range(len(result)))).astype(int)
    result["lon"] = result["tok"].astype(float)
    result["lat"] = 0.0
    return result[["traj_id", "timestamp", "lon", "lat", "tok"]].reset_index(drop=True)


class MTNetAttackGenModel:
    """Normalize MTNet's list-of-token-frames output for shared attacks."""

    def __init__(self, **config):
        from dp_traj_bench.generators.mtnet.genmodel_wrapper import MTNetGenModel

        self.model = MTNetGenModel(**config)

    def fit(self, trajectories):
        token_trajectories = []
        for trajectory in trajectories:
            if "tok" not in trajectory:
                raise ValueError("MTNet attack input must retain the 'tok' column")
            token_trajectories.append(
                pd.DataFrame({"traj_id": trajectory["traj_id"], "pos": range(len(trajectory)), "tok": trajectory["tok"]})
            )
        self.model.fit(token_trajectories)

    def generate_samples(self, num_trajs):
        generated = self.model.generate_samples(num_trajs)
        parts = []
        for traj_id, trajectory in enumerate(generated):
            view = _token_attack_view(trajectory)
            view["traj_id"] = traj_id
            parts.append(view)
        if not parts:
            return pd.DataFrame(columns=["traj_id", "timestamp", "lon", "lat", "tok"])
        return pd.concat(parts, ignore_index=True)


def load_attack_trajectories(method: str, data_path: str, limit: int | None = None):
    """Load method-native data while returning canonical per-trajectory frames."""
    if method == "mtnet":
        # The public demo CSV carries both canonical coordinates and MTNet
        # tokens, so every bundled backend can consume the same small dataset.
        header = Path(data_path).read_text(encoding="utf-8").splitlines()[0]
        if "traj_id" in header and "tok" in header:
            points = Schema.enforce(pd.read_csv(data_path))
            trajectories = [
                _token_attack_view(group.reset_index(drop=True))
                for _, group in points.groupby("traj_id", sort=False)
            ]
        else:
            trajectories = [_token_attack_view(t) for t in load_mtnet_trajs_csv(data_path)]
    elif method == "puts":
        path = Path(data_path)
        if path.is_file():
            points = Schema.enforce(pd.read_csv(path))
            trajectories = []
            demo_pgeom = ";".join([
                "116.2000,39.7500", "116.2010,39.7508",
                "116.2450,39.7860", "116.2460,39.7868",
                "116.2900,39.8220", "116.2910,39.8228",
                "116.3350,39.8580", "116.3360,39.8588",
                "116.3800,39.8930", "116.3810,39.8940",
            ])
            for _, group in points.groupby("traj_id", sort=False):
                trajectory = group.reset_index(drop=True).copy()
                trajectory["_pgeom"] = demo_pgeom
                # The public demo uses a five-segment synthetic line network.
                trajectory["_cpath"] = "0,1,2,3,4"
                trajectory["_opath"] = "0,0,1,1,2,2,3,3,4,4"
                trajectories.append(trajectory)
        else:
            from dp_traj_bench.generators.puts.genmodel_wrapper import load_puts_dataset

            trajectories = load_puts_dataset(data_path, limit=limit)
    else:
        points = Schema.enforce(pd.read_csv(data_path))
        trajectories = [g.reset_index(drop=True) for _, g in points.groupby("traj_id", sort=False)]
    return trajectories[:limit] if limit is not None else trajectories


def build_method_factory(method: str, epsilon: float, seed: int, config: dict | None = None):
    """Create a fresh-model factory without changing vendored implementations."""
    cfg = dict(config or {})
    cfg.setdefault("seed", seed)
    if method == "privtrace":
        from dp_traj_bench.generators.privtrace.adapter import PrivTraceAdapter
        from dp_traj_bench.generators.privtrace.genmodel_wrapper import PrivTraceGenModel

        cfg.setdefault("epsilon", epsilon)
        return lambda: PrivTraceGenModel(PrivTraceAdapter, cfg)
    if method == "adatrace":
        from dp_traj_bench.generators.adatrace.adapter import AdaTraceAdapter
        from dp_traj_bench.generators.adatrace.genmodel_wrapper import AdaTraceGenModel

        cfg.setdefault("epsilon", epsilon)
        return lambda: AdaTraceGenModel(AdaTraceAdapter, cfg)
    if method == "mtnet":
        cfg.setdefault("repo_dir", str(THIRD_PARTY / "mtnet" / "MTNet"))
        cfg.setdefault("base_static_dir", str(THIRD_PARTY / "mtnet" / "MTNet" / "data"))
        cfg.setdefault("city", "demo")
        cfg.setdefault("python_exec", sys.executable)
        cfg.setdefault("dp_enabled", True)
        # MTNet exposes DP-SGD controls rather than a direct epsilon argument.
        return lambda: MTNetAttackGenModel(**cfg)
    if method == "puts":
        from dp_traj_bench.generators.puts.genmodel_wrapper import PutsGenModel

        cfg.setdefault("repo_dir", str(THIRD_PARTY / "Puts"))
        cfg.setdefault("python_exec", sys.executable)
        cfg.setdefault("sum_epsilon", epsilon)
        return lambda: PutsGenModel(**cfg)
    if method == "sprt":
        from dp_traj_bench.generators.sprt.genmodel_wrapper import SPRTGenModel

        cfg.setdefault("epsilon", epsilon)
        cfg.setdefault("cell_count", 3)
        cfg.setdefault("stable_mode", True)
        cfg.setdefault("attacks_on", False)
        cfg.setdefault("select_with_replacement", False)
        return lambda: SPRTGenModel(cfg)
    raise ValueError(f"Unknown method {method!r}; choose one of {METHODS}")
