"""Reusable membership and location inference benchmark orchestration.

Third-party generators are intentionally kept behind the small ``GenModel``
protocol used here: a fresh instance must support ``fit(list[DataFrame])`` and
``generate_samples(number_of_trajectories)``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import random
from typing import Callable, Protocol, Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score

from .synthetic_attacks.lia_classifier import LIAttackClassifierRandomForest
from .mia_attacks import create_mia_attack


class GenModel(Protocol):
    def fit(self, trajectories: list[pd.DataFrame]) -> None: ...

    def generate_samples(self, num_trajs: int) -> pd.DataFrame: ...


GenModelFactory = Callable[[], GenModel]


@dataclass(frozen=True)
class MIAConfig:
    train_size: int = 50
    synthetic_size: int = 50
    shadow_models: int = 20
    evaluation_trials: int = 20
    grid_size: tuple[int, int] = (10, 10)
    n_estimators: int = 200
    seed: int = 42
    feature_set: str = "release-grid"
    top_k_cells: int = 20
    time_bins: int = 24
    time_mode: str = "off"
    enable_bigram: bool = True
    bigram_topk: int = 50
    enable_knn: bool = True
    knn_k: tuple[int, ...] = (1, 5)
    knn_max_trajs: int = 200
    target_topk_sim: int = 5
    attack_method: str = "shadow-rf"
    attack_threshold: float = 0.5
    attack_params: dict | None = None


@dataclass(frozen=True)
class LIAConfig:
    train_size: int = 50
    synthetic_size: int = 50
    evaluation_trials: int = 20
    grid_size: tuple[int, int] = (10, 10)
    prefix_len: int = 8
    n_estimators: int = 200
    attempt_linkage: bool = True
    seed: int = 42
    support_topk: int = 5


def prepare_trajectories(df: pd.DataFrame) -> list[pd.DataFrame]:
    """Convert canonical point data to ordered, per-trajectory frames."""
    required = {"traj_id", "timestamp", "lon", "lat"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Trajectory data is missing columns: {sorted(missing)}")
    return [
        group.sort_values("timestamp", kind="stable").reset_index(drop=True)
        for _, group in df.groupby("traj_id", sort=False)
    ]


def concat_trajectories(trajectories: Sequence[pd.DataFrame]) -> pd.DataFrame:
    """Build canonical point data while assigning release-local trajectory IDs."""
    parts = []
    for traj_id, trajectory in enumerate(trajectories):
        if trajectory.empty:
            continue
        part = trajectory.copy()
        part["traj_id"] = traj_id
        parts.append(part[["traj_id", "timestamp", "lon", "lat"]])
    if not parts:
        return pd.DataFrame(columns=["traj_id", "timestamp", "lon", "lat"])
    return pd.concat(parts, ignore_index=True)


def _bounds(trajectories: Sequence[pd.DataFrame]) -> tuple[float, float, float, float]:
    points = concat_trajectories(trajectories)
    if points.empty:
        raise ValueError("Cannot fit attack bounds from empty trajectories")
    return (
        float(points.lon.min()), float(points.lon.max()),
        float(points.lat.min()), float(points.lat.max()),
    )


class _ReleaseFeatures:
    """Fixed-size release features: grid density and trajectory length moments."""

    def __init__(self, bounds, grid_size):
        self.bounds = bounds
        self.grid_size = grid_size

    def extract(self, release: pd.DataFrame) -> np.ndarray:
        gx, gy = self.grid_size
        min_lon, max_lon, min_lat, max_lat = self.bounds
        if release.empty:
            return np.zeros(gx * gy + 4, dtype=np.float32)
        x = (release.lon.to_numpy(float) - min_lon) / (max_lon - min_lon + 1e-12)
        y = (release.lat.to_numpy(float) - min_lat) / (max_lat - min_lat + 1e-12)
        ix = np.clip((np.clip(x, 0, 1 - 1e-9) * gx).astype(int), 0, gx - 1)
        iy = np.clip((np.clip(y, 0, 1 - 1e-9) * gy).astype(int), 0, gy - 1)
        hist = np.bincount(ix * gy + iy, minlength=gx * gy).astype(np.float32)
        hist /= max(float(hist.sum()), 1.0)
        lengths = release.groupby("traj_id", sort=False).size().to_numpy(float)
        stats = np.array([
            len(lengths), lengths.mean(), lengths.std(), lengths.max()
        ], dtype=np.float32)
        return np.concatenate([hist, stats])

    @property
    def feature_dim(self) -> int:
        return int(self.grid_size[0] * self.grid_size[1] + 4)


def _mia_features(pool, target, cfg):
    if cfg.feature_set == "release-grid":
        return _ReleaseFeatures(_bounds(pool + [target]), cfg.grid_size)
    if cfg.feature_set != "trajectory-target":
        raise ValueError(
            "feature_set must be 'release-grid' or 'trajectory-target'"
        )
    from .feature_sets.traj_features import TrajFeatureSet, TrajTargetFeatureSet

    base = TrajFeatureSet(
        grid_size=cfg.grid_size,
        top_k_cells=cfg.top_k_cells,
        time_bins=cfg.time_bins,
        time_mode=cfg.time_mode,
        enable_bigram=cfg.enable_bigram,
        bigram_topk=cfg.bigram_topk,
        enable_knn=cfg.enable_knn,
        knn_k_list=cfg.knn_k,
        knn_max_trajs=cfg.knn_max_trajs,
        random_state=cfg.seed,
    )
    # Fit only on the non-target candidate pool, so feature construction does
    # not reveal target membership to the attacker.
    base.fit(concat_trajectories(pool))
    return TrajTargetFeatureSet(base, target, topk_sim=cfg.target_topk_sim)


def _candidate_indices(pool, target):
    return [i for i, trajectory in enumerate(pool) if not trajectory.equals(target)]


def _paired_training_sets(pool, target, size, rnd):
    candidates = _candidate_indices(pool, target)
    if not candidates:
        raise ValueError("MIA/LIA requires at least one non-target trajectory")
    base_size = max(0, size - 1)
    base = rnd.sample(candidates, base_size) if len(candidates) >= base_size else [rnd.choice(candidates) for _ in range(base_size)]
    alternatives = [i for i in candidates if i not in base] or candidates
    out_set = [pool[i] for i in base] + [pool[rnd.choice(alternatives)]]
    in_set = [pool[i] for i in base] + [target]
    return out_set, in_set


def _release(gen_ctor, training_set, synthetic_size):
    model = gen_ctor()
    model.fit(training_set)
    release = model.generate_samples(synthetic_size)
    if isinstance(release, (list, tuple)):
        release = concat_trajectories(release)
    if not isinstance(release, pd.DataFrame):
        raise TypeError(
            "generate_samples() must return a DataFrame or list of trajectory DataFrames"
        )
    required = {"traj_id", "timestamp", "lon", "lat"}
    missing = required - set(release.columns)
    if missing:
        raise ValueError(f"Generated release is missing columns: {sorted(missing)}")
    return release.sort_values(["traj_id", "timestamp"], kind="stable").reset_index(drop=True)


def run_mia_benchmark(
    trajectories: Sequence[pd.DataFrame], target: pd.DataFrame,
    gen_ctor: GenModelFactory, config: MIAConfig | None = None,
) -> dict:
    """Run a balanced shadow-model membership inference experiment."""
    cfg = config or MIAConfig()
    pool = list(trajectories)
    if cfg.train_size < 1 or cfg.shadow_models < 1 or cfg.evaluation_trials < 2:
        raise ValueError("MIA sizes must be positive and evaluation_trials must be >= 2")
    rnd = random.Random(cfg.seed)
    features = _mia_features(pool, target, cfg)
    train_x, train_y = [], []
    for _ in range(cfg.shadow_models):
        out_set, in_set = _paired_training_sets(pool, target, cfg.train_size, rnd)
        train_x.extend([
            features.extract(_release(gen_ctor, out_set, cfg.synthetic_size)),
            features.extract(_release(gen_ctor, in_set, cfg.synthetic_size)),
        ])
        train_y.extend([0, 1])

    attack_config = dict(cfg.attack_params or {})
    attack_config.setdefault("seed", cfg.seed)
    attack_config.setdefault("n_estimators", cfg.n_estimators)
    attacker = create_mia_attack(cfg.attack_method, **attack_config)
    attacker.fit(np.stack(train_x), np.asarray(train_y))

    test_x, test_y = [], []
    pairs = (cfg.evaluation_trials + 1) // 2
    for _ in range(pairs):
        out_set, in_set = _paired_training_sets(pool, target, cfg.train_size, rnd)
        test_x.extend([
            features.extract(_release(gen_ctor, out_set, cfg.synthetic_size)),
            features.extract(_release(gen_ctor, in_set, cfg.synthetic_size)),
        ])
        test_y.extend([0, 1])
    test_x = np.stack(test_x[:cfg.evaluation_trials])
    y_true = np.asarray(test_y[:cfg.evaluation_trials])
    scores = np.asarray(attacker.score(test_x), dtype=float).reshape(-1)
    if len(scores) != len(y_true) or not np.isfinite(scores).all():
        raise ValueError("MIA attack score() must return one finite score per sample")
    y_pred = (scores >= cfg.attack_threshold).astype(int)
    tpr = float(y_pred[y_true == 1].mean())
    fpr = float(y_pred[y_true == 0].mean())
    return {
        "attack": "mia", "mia_method": cfg.attack_method, "config": asdict(cfg),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "auc": float(roc_auc_score(y_true, scores)),
        "tpr": tpr, "fpr": fpr, "advantage": tpr - fpr,
        "feature_dim": int(features.feature_dim),
        "samples": int(len(y_true)),
    }


def run_lia_benchmark(
    trajectories: Sequence[pd.DataFrame], target: pd.DataFrame,
    gen_ctor: GenModelFactory, config: LIAConfig | None = None,
) -> dict:
    """Infer a target trajectory's destination from its observed prefix."""
    cfg = config or LIAConfig()
    pool = list(trajectories)
    if len(target) < 2:
        raise ValueError("LIA target must contain at least two points")
    return _run_release_feature_lia(pool, target, gen_ctor, cfg)


def _run_release_feature_lia(pool, target, gen_ctor, cfg):
    """Original-demo LIA: train on reference trajectories, query each release."""
    bounds = _bounds(pool + [target])
    linkage_attacker = LIAttackClassifierRandomForest(
        grid_size=cfg.grid_size, prefix_len=cfg.prefix_len, bounds=bounds,
        seed=cfg.seed, n_estimators=cfg.n_estimators,
    )
    reference_release = concat_trajectories(pool)
    from .feature_sets.lia_features import LIAReleaseSupportFeatures
    extractor = LIAReleaseSupportFeatures(
        bounds, grid_size=cfg.grid_size, topk=cfg.support_topk
    )

    def extract(partial, release):
        return extractor.extract(partial, release)

    feature_dim = extractor.feature_dim

    train_x, train_y = [], []
    for trajectory in pool:
        partial, destination = linkage_attacker._mask_destination(trajectory)
        if len(partial) == 0:
            continue
        train_x.append(extract(partial, reference_release))
        train_y.append(linkage_attacker._dest_to_cell(destination))
    if len(train_x) < 2 or len(set(train_y)) < 2:
        raise ValueError("Rich LIA requires at least two reference destination classes")
    classifier = RandomForestClassifier(
        n_estimators=cfg.n_estimators, random_state=cfg.seed, n_jobs=-1
    ).fit(np.stack(train_x), np.asarray(train_y))

    partial, destination = linkage_attacker._mask_destination(target)
    true_cell = linkage_attacker._dest_to_cell(destination)
    rnd = random.Random(cfg.seed)
    records = []
    linkage = {0: [], 1: []}
    for _ in range((cfg.evaluation_trials + 1) // 2):
        out_set, in_set = _paired_training_sets(pool, target, cfg.train_size, rnd)
        for membership, training_set in ((0, out_set), (1, in_set)):
            release = _release(gen_ctor, training_set, cfg.synthetic_size)
            released = linkage_attacker._prepare_trajs(release)
            linked = None
            if cfg.attempt_linkage:
                linked = linkage_attacker._try_linkage_unique(released, partial)
            linkage[membership].append(int(linked is not None))
            if linked is not None:
                _, linked_destination = linkage_attacker._mask_destination(linked)
                prediction = linkage_attacker._dest_to_cell(linked_destination)
            else:
                prediction = int(classifier.predict(
                    extract(partial, release).reshape(1, -1)
                )[0])
            records.append((membership, int(prediction == true_cell)))
    records = records[:cfg.evaluation_trials]
    in_success = [success for member, success in records if member == 1]
    out_success = [success for member, success in records if member == 0]
    p_in = float(np.mean(in_success)) if in_success else 0.0
    p_out = float(np.mean(out_success)) if out_success else 0.0
    return {
        "attack": "lia", "config": asdict(cfg), "target_cell": int(true_cell),
        "accuracy": float(np.mean([success for _, success in records])),
        "success_if_member": p_in, "success_if_nonmember": p_out,
        "advantage": p_in - p_out,
        "linkage_rate_if_member": float(np.mean(linkage[1])),
        "linkage_rate_if_nonmember": float(np.mean(linkage[0])),
        "feature_dim": int(feature_dim), "samples": int(len(records)),
    }
