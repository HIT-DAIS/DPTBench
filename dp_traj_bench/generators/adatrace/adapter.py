# dp_traj_bench/generators/adatrace/adapter.py
from __future__ import annotations

import os
import sys
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple

from dp_traj_bench.generators.base_adapter import BaseGeneratorAdapter

from dp_traj_bench.third_party.Adatrace.api import run_with_xy_trajs


class AdaTraceAdapter(BaseGeneratorAdapter):
    """
    与 PrivTraceAdapter 风格完全一致：
    fit(train_df): 缓存训练集的 xy 轨迹列表（按 user_id 排序）
    sample(m): 选择 m 条训练轨迹作为输入，调用 run_with_xy_trajs 生成合成轨迹
    输出列：traj_id, lat, lon, timestamp
    """

    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config=config)
        cfg = self.config or {}

        self._xy_trajs: List[List[Tuple[float, float]]] = []
        self._traj_count = 0

        self._epsilon = float(cfg.get("epsilon", 1.0))
        self._seed = int(cfg.get("seed", 123))
        self._dataset_name = cfg.get("dataset_name", "bench_temp")

        self._cell_count = int(cfg.get("cell_count", 6))
        self._attacks_on = bool(cfg.get("attacks_on", False))
        self._stable_mode = bool(cfg.get("stable_mode", True))
        self._interp = bool(cfg.get("interp", True))
        self._budget_weights = tuple(cfg.get("budget_weights", (0.05, 0.35, 0.50, 0.10)))

        self._ts_mode = cfg.get("timestamp_mode", "sequential")
        self._select_with_replacement = bool(cfg.get("select_with_replacement", True))
        self._input_chunk_size = int(cfg.get("input_chunk_size", 0))
        self._verbose = bool(cfg.get("verbose", False))

        self._rng = np.random.default_rng(self._seed)

    def fit(self, train_df: pd.DataFrame):
        required = {"user_id", "timestamp", "lon", "lat"}
        if not required.issubset(train_df.columns):
            raise ValueError("AdaTraceAdapter.fit 需要列：user_id, timestamp, lon, lat。")

        df = train_df.sort_values(["user_id", "timestamp"]).reset_index(drop=True)
        self._xy_trajs = []

        for _, g in df.groupby("user_id", sort=False):
            xs = g["lon"].to_numpy().astype(float)
            ys = g["lat"].to_numpy().astype(float)
            self._xy_trajs.append(list(zip(xs, ys)))

        self._traj_count = len(self._xy_trajs)

        cfg = self.config or {}
        self._epsilon = float(cfg.get("epsilon", self._epsilon))
        self._seed = int(cfg.get("seed", self._seed))
        self._dataset_name = cfg.get("dataset_name", self._dataset_name)

        self._cell_count = int(cfg.get("cell_count", self._cell_count))
        self._attacks_on = bool(cfg.get("attacks_on", self._attacks_on))
        self._stable_mode = bool(cfg.get("stable_mode", self._stable_mode))
        self._interp = bool(cfg.get("interp", self._interp))
        self._budget_weights = tuple(cfg.get("budget_weights", self._budget_weights))

        self._ts_mode = cfg.get("timestamp_mode", self._ts_mode)
        self._select_with_replacement = bool(cfg.get("select_with_replacement", self._select_with_replacement))
        self._input_chunk_size = int(cfg.get("input_chunk_size", self._input_chunk_size))
        self._verbose = bool(cfg.get("verbose", self._verbose))

        self._rng = np.random.default_rng(self._seed)
        self._is_fitted = True

    def sample(self, m: int) -> pd.DataFrame:
        if not self._is_fitted:
            raise RuntimeError("AdaTraceAdapter: 请先调用 fit(train_df).")

        rng = self._rng
        if self._traj_count == 0:
            return pd.DataFrame(columns=["traj_id", "lat", "lon", "timestamp"])

        k = self._traj_count if (m is None or m <= 0) else m

        if self._select_with_replacement:
            sel_idx = rng.integers(0, self._traj_count, size=k)
        else:
            k = min(k, self._traj_count)
            sel_idx = rng.choice(self._traj_count, size=k, replace=False)

        sel_idx = np.array(sel_idx, dtype=int)

        if self._input_chunk_size > 0 and len(sel_idx) > self._input_chunk_size:
            batches = np.array_split(sel_idx, int(np.ceil(len(sel_idx) / self._input_chunk_size)))
        else:
            batches = [sel_idx]

        rows = []
        base_tid = 0

        for b in batches:
            in_xy_trajs = [self._xy_trajs[i] for i in b.tolist()]

            if self._verbose:
                print(
                    f"[AdaTraceAdapter] call AdaTrace: "
                    f"in_trajs={len(in_xy_trajs)}, "
                    f"eps={self._epsilon}, "
                    f"cell_count={self._cell_count}, "
                    f"attacks_on={self._attacks_on}, "
                    f"stable_mode={self._stable_mode}",
                    flush=True,
                )

            synth_trajs = run_with_xy_trajs(
                in_xy_trajs,
                dataset_name=self._dataset_name,
                epsilon=float(self._epsilon),
                seed=int(self._seed),
                cell_count=int(self._cell_count),
                attacks_on=bool(self._attacks_on),
                stable_mode=bool(self._stable_mode),
                interp=bool(self._interp),
                budget_weights=tuple(self._budget_weights),
            )

            for t_local, traj in enumerate(synth_trajs):
                tid = base_tid + t_local
                t0 = int(rng.integers(1_700_000_000, 1_800_000_000))
                ts_counter = 0

                for p in traj:
                    if isinstance(p, (list, tuple)):
                        x = float(p[0])
                        y = float(p[1])
                        ts = int(p[2]) if len(p) >= 3 else None
                    elif isinstance(p, dict):
                        x = float(p.get("lon") or p.get("x"))
                        y = float(p.get("lat") or p.get("y"))
                        ts = p.get("timestamp")
                        ts = int(ts) if ts is not None else None
                    else:
                        raise ValueError(f"未知点类型: {type(p)}")

                    if ts is None:
                        if self._ts_mode == "sequential":
                            ts = t0 + ts_counter
                            ts_counter += 1
                        else:
                            ts = int(rng.integers(1_700_000_000, 1_800_000_000))

                    rows.append({"traj_id": tid, "lat": y, "lon": x, "timestamp": ts})

            base_tid += len(synth_trajs)

        df = pd.DataFrame(rows)
        if len(df) == 0:
            return pd.DataFrame(columns=["traj_id", "lat", "lon", "timestamp"])

        return df[["traj_id", "lat", "lon", "timestamp"]].sort_values(
            ["traj_id", "timestamp"]
        ).reset_index(drop=True)
