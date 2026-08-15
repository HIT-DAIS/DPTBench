import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from dp_traj_bench.privacy.benchmark import (
    LIAConfig,
    MIAConfig,
    prepare_trajectories,
    run_lia_benchmark,
    run_mia_benchmark,
)
from dp_traj_bench.privacy.attacks import run_mia
from dp_traj_bench.privacy.methods import load_attack_trajectories, parse_method_config
from dp_traj_bench.privacy.mia_attacks import register_mia_attack
from dp_traj_bench.privacy.feature_sets.traj_features import (
    TrajFeatureSet,
    TrajTargetFeatureSet,
)


def make_points(n_trajs=16, points_per_traj=4):
    rows = []
    for tid in range(n_trajs):
        for step in range(points_per_traj):
            rows.append({
                "traj_id": tid,
                "timestamp": step,
                "lon": 110.0 + tid * 0.01 + step * 0.001,
                "lat": 30.0 + tid * 0.01 + step * 0.001,
            })
    return pd.DataFrame(rows)


class CopyingGenModel:
    """Small deterministic test double for the external generator protocol."""

    def fit(self, trajectories):
        self.trajectories = [trajectory.copy() for trajectory in trajectories]

    def generate_samples(self, num_trajs):
        parts = []
        for new_id in range(num_trajs):
            part = self.trajectories[new_id % len(self.trajectories)].copy()
            part["traj_id"] = new_id
            parts.append(part[["traj_id", "timestamp", "lon", "lat"]])
        return pd.concat(parts, ignore_index=True)


class CopyingListGenModel(CopyingGenModel):
    def generate_samples(self, num_trajs):
        points = super().generate_samples(num_trajs)
        return [group.reset_index(drop=True) for _, group in points.groupby("traj_id", sort=False)]


class MeanScoreMIA:
    """External-style test attacker proving the registry boundary."""

    def __init__(self, **_):
        self.center = 0.0

    def fit(self, features, labels):
        self.center = float(features.mean())

    def score(self, features):
        return (features.mean(axis=1) >= self.center).astype(float)


class PrivacyBenchmarkTests(unittest.TestCase):
    def setUp(self):
        trajectories = prepare_trajectories(make_points())
        self.target = trajectories[0]
        self.pool = trajectories[1:]
        self.gen_ctor = CopyingGenModel

    def test_mia_runs_balanced_shadow_experiment(self):
        result = run_mia_benchmark(
            self.pool,
            self.target,
            self.gen_ctor,
            MIAConfig(
                train_size=10,
                synthetic_size=10,
                shadow_models=3,
                evaluation_trials=4,
                grid_size=(4, 4),
                n_estimators=10,
                seed=7,
            ),
        )
        self.assertEqual(result["attack"], "mia")
        self.assertEqual(result["samples"], 4)
        self.assertGreaterEqual(result["auc"], 0.0)
        self.assertLessEqual(result["auc"], 1.0)
        self.assertAlmostEqual(result["advantage"], result["tpr"] - result["fpr"])

    def test_custom_mia_attacker_can_be_registered(self):
        register_mia_attack("test-mean-score", MeanScoreMIA, replace=True)
        result = run_mia_benchmark(
            self.pool, self.target, self.gen_ctor,
            MIAConfig(
                train_size=8, synthetic_size=8, shadow_models=2,
                evaluation_trials=2, grid_size=(4, 4), seed=5,
                attack_method="test-mean-score",
            ),
        )
        self.assertEqual(result["mia_method"], "test-mean-score")
        self.assertEqual(result["samples"], 2)

    def test_legacy_mia_dispatch_rejects_fixed_release_only(self):
        with self.assertRaisesRegex(ValueError, "fixed real/synthetic pair is insufficient"):
            run_mia(make_points(), make_points(), {})

    def test_lia_reports_destination_and_linkage_metrics(self):
        result = run_lia_benchmark(
            self.pool,
            self.target,
            self.gen_ctor,
            LIAConfig(
                train_size=12,
                synthetic_size=12,
                evaluation_trials=4,
                grid_size=(4, 4),
                prefix_len=2,
                n_estimators=10,
                seed=7,
            ),
        )
        self.assertEqual(result["attack"], "lia")
        self.assertEqual(result["samples"], 4)
        self.assertGreaterEqual(result["target_cell"], 0)
        self.assertAlmostEqual(
            result["advantage"],
            result["success_if_member"] - result["success_if_nonmember"],
        )

    def test_list_returning_generator_is_normalized(self):
        result = run_mia_benchmark(
            self.pool,
            self.target,
            CopyingListGenModel,
            MIAConfig(
                train_size=10, synthetic_size=10, shadow_models=2,
                evaluation_trials=2, grid_size=(4, 4), n_estimators=5, seed=3,
            ),
        )
        self.assertEqual(result["samples"], 2)

    def test_trajectory_target_features_are_fixed_and_deterministic(self):
        reference = pd.concat(self.pool, ignore_index=True)
        base = TrajFeatureSet(
            grid_size=(4, 4), top_k_cells=8, time_mode="off",
            bigram_topk=10, knn_k_list=(1, 3), knn_max_trajs=5,
            random_state=11,
        )
        base.fit(reference)
        features = TrajTargetFeatureSet(base, self.target, topk_sim=3)
        release = CopyingGenModel()
        release.fit(self.pool[:5])
        sample = release.generate_samples(5)
        first = features.extract(sample)
        second = features.extract(sample)
        self.assertEqual(len(first), features.feature_dim)
        np.testing.assert_array_equal(first, second)

    def test_mia_runs_with_original_target_aware_features(self):
        result = run_mia_benchmark(
            self.pool,
            self.target,
            self.gen_ctor,
            MIAConfig(
                train_size=8, synthetic_size=8, shadow_models=2,
                evaluation_trials=2, grid_size=(4, 4), n_estimators=5,
                seed=9, feature_set="trajectory-target", top_k_cells=8,
                bigram_topk=10, knn_max_trajs=5,
            ),
        )
        self.assertEqual(result["config"]["feature_set"], "trajectory-target")
        self.assertGreater(result["feature_dim"], 4 * 4 + 4)

    def test_lia_uses_release_support_features(self):
        result = run_lia_benchmark(
            self.pool, self.target, self.gen_ctor,
            LIAConfig(
                train_size=8, synthetic_size=8, evaluation_trials=2,
                grid_size=(4, 4), n_estimators=5, seed=9,
                support_topk=3, attempt_linkage=False,
            ),
        )
        self.assertEqual(result["feature_dim"], 2 * 16 + 16)
        self.assertEqual(result["samples"], 2)

    def test_long_inline_method_config_is_not_treated_as_a_path(self):
        value = '{"dataset_name":"' + ("x" * 300) + '","timeout_sec":120}'
        config = parse_method_config(value)
        self.assertEqual(config["timeout_sec"], 120)
        self.assertEqual(len(config["dataset_name"]), 300)

    def test_privtrace_sample_uses_full_fitted_training_set(self):
        from dp_traj_bench.generators.privtrace.adapter import PrivTraceAdapter

        points = make_points(n_trajs=3, points_per_traj=3).rename(
            columns={"traj_id": "user_id"}
        )
        adapter = PrivTraceAdapter({"epsilon": 10, "seed": 7})
        adapter.fit(points)
        generated = [[(110.0, 30.0), (110.1, 30.1)]]
        with patch(
            "dp_traj_bench.generators.privtrace.adapter.run_with_xy_trajs",
            return_value=generated,
        ) as run:
            result = adapter.sample(1)

        self.assertEqual(len(run.call_args.args[0]), 3)
        self.assertEqual(run.call_args.kwargs["traj_num_to_generate"], 1)
        self.assertEqual(result["traj_id"].nunique(), 1)

    def test_one_demo_dataset_loads_for_all_input_representations(self):
        path = "data/demo_trajectories.csv"
        coordinate = load_attack_trajectories("adatrace", path)
        token = load_attack_trajectories("mtnet", path)
        road = load_attack_trajectories("puts", path)
        sprt = load_attack_trajectories("sprt", path)
        self.assertEqual(len(coordinate), 12)
        self.assertEqual(len(token), 12)
        self.assertEqual(len(road), 12)
        self.assertEqual(len(sprt), 12)
        self.assertIn("tok", token[0].columns)
        self.assertTrue({"_pgeom", "_cpath", "_opath"}.issubset(road[0].columns))

if __name__ == "__main__":
    unittest.main()
