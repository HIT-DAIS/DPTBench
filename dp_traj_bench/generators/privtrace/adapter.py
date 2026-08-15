# dp_traj_bench/generators/privtrace/adapter.py
import os, sys, pandas as pd, numpy as np
from typing import Dict, Any, List, Tuple

# Base adapter（若你已有 BaseGenerator 可改继承）
from dp_traj_bench.generators.base_adapter import BaseGeneratorAdapter

# PrivTrace uses top-level imports internally, so expose its actual package root.
TP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../third_party/PrivTrace"))
if TP_DIR not in sys.path:
    sys.path.insert(0, TP_DIR)

from dp_traj_bench.third_party.PrivTrace.api import run_with_xy_trajs, _parse_generated_file
from dp_traj_bench.third_party.PrivTrace.config import folder_and_file_names as privtrace_files

class PrivTraceAdapter(BaseGeneratorAdapter):
    """
    将原始的 generate() 拆成 fit()/sample()。
    fit(train_df): 缓存训练集的 xy 轨迹列表（按 user_id 排序）。
    sample(m): 使用 fit 缓存的训练集建模，并生成 m 条合成轨迹。
    输出 DataFrame 列：traj_id, lat, lon, timestamp
    """
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config=config)
        cfg = self.config or {}
        self._xy_trajs: List[List[Tuple[float,float]]] = []
        self._traj_count = 0
        self._epsilon = float(self.config.get("epsilon", 999))
        self._seed = int(self.config.get("seed", 123))
        self._dataset_name = self.config.get("dataset_name", "bench_temp")
        self._ts_mode = self.config.get("timestamp_mode", "sequential")  # 'sequential' or 'from_input'
         #  新增：RNG、超时、选择策略、分批与日志
        self._timeout_sec = int(self.config.get("timeout_sec", 45))
        self._select_with_replacement = bool(self.config.get("select_with_replacement", True))
        self._input_chunk_size = int(self.config.get("input_chunk_size", 0))  # 0 表示不分批
        self._input_trajectory_count = int(self.config.get("input_trajectory_count", 0))
        self._verbose = bool(self.config.get("verbose", False))
        self._l1_init = cfg.get("level1_initial_parameter", 150.0)
        self._l1_thresh = cfg.get("level1_divide_threshold", 20)
        self._l2_init = cfg.get("level2_initial_parameter", 50.0)
        self._l2_thresh = cfg.get("level2_divide_threshold", 3)
        self._traj_num_to_generate = cfg.get("trajectory_number_to_generate", None)

        self._rng = np.random.default_rng(self._seed)
    # ---- 将你原来 generate 的前半部分搬到 fit ----
    def fit(self, train_df: pd.DataFrame):
        required = {"user_id","timestamp","lon","lat"}
        if not required.issubset(train_df.columns):
            raise ValueError("PrivTraceAdapter.fit 需要列：user_id, timestamp, lon, lat。")
        df = train_df.sort_values(["user_id","timestamp"]).reset_index(drop=True)
        self._xy_trajs = []
        for _, g in df.groupby("user_id", sort=False):
            xs = g["lon"].to_numpy().astype(float)
            ys = g["lat"].to_numpy().astype(float)
            self._xy_trajs.append(list(zip(xs, ys)))
        self._traj_count = len(self._xy_trajs)
         # 更新参数
        cfg = self.config or {}
        self._epsilon = float(self.config.get("epsilon", self._epsilon))
        self._seed = int(self.config.get("seed", self._seed))
        self._dataset_name = self.config.get("dataset_name", self._dataset_name)
        self._ts_mode = self.config.get("timestamp_mode", self._ts_mode)
        self._timeout_sec = int(self.config.get("timeout_sec", self._timeout_sec))
        self._select_with_replacement = bool(self.config.get("select_with_replacement", self._select_with_replacement))
        self._input_chunk_size = int(self.config.get("input_chunk_size", self._input_chunk_size))
        self._input_trajectory_count = int(self.config.get("input_trajectory_count", self._input_trajectory_count))
        self._verbose = bool(self.config.get("verbose", self._verbose))
        self._l1_init = cfg.get("level1_initial_parameter", self._l1_init)
        self._l1_thresh = cfg.get("level1_divide_threshold", self._l1_thresh)
        self._l2_init = cfg.get("level2_initial_parameter", self._l2_init)
        self._l2_thresh = cfg.get("level2_divide_threshold", self._l2_thresh)
        self._traj_num_to_generate = self.config.get(
            "trajectory_number_to_generate",
            self.config.get("traj_num_to_generate", self._traj_num_to_generate),
        )

        #  关键：重建实例 RNG
        self._rng = np.random.default_rng(self._seed)
        self._is_fitted = True

    def sample(self, m: int) -> pd.DataFrame:
      if not self._is_fitted:
        raise RuntimeError("PrivTraceAdapter: 请先调用 fit(train_df).")
      rng = self._rng
      if self._traj_count == 0:
        return pd.DataFrame(columns=["traj_id","lat","lon","timestamp"])

    # sample(m) 中的 m 是输出规模；训练输入默认使用 fit() 的完整集合。
      k = self._traj_count
      if self._input_trajectory_count > 0:
        k = min(k, self._input_trajectory_count)

    #  选择策略：默认无放回（可通过 config 切换）
      if self._select_with_replacement:
        sel_idx = rng.integers(0, self._traj_count, size=k)
      else:
        k = min(k, self._traj_count)
        sel_idx = rng.choice(self._traj_count, size=k, replace=False)
      sel_idx = np.array(sel_idx, dtype=int)

    #  分批调用 PrivTrace（避免一次塞太多卡住）
      if self._input_chunk_size > 0 and len(sel_idx) > self._input_chunk_size:
        batches = np.array_split(sel_idx, int(np.ceil(len(sel_idx)/self._input_chunk_size)))
      else:
        batches = [sel_idx]

      rows = []
      base_tid = 0
      for b in batches:
        in_xy_trajs = [self._xy_trajs[i] for i in b.tolist()]
        configured_output = os.path.join(TP_DIR, privtrace_files.result_file_name)
        # The vendored API cleans its hard-coded output name, but the writer
        # uses the configured name. Clean that runtime artifact here so a
        # failed run can never be mistaken for a fresh result.
        if os.path.isfile(configured_output):
            os.remove(configured_output)
        cfg = self.config or {}
        l1_init = self.config.get("level1_initial_parameter", None)
        l1_thresh = self.config.get("level1_divide_threshold", None)
        l2_init = self.config.get("level2_initial_parameter", None)
        l2_thresh = self.config.get("level2_divide_threshold", None)
        traj_num = self._traj_num_to_generate
        if traj_num is None:
            traj_num = m
        if self._verbose:
            print(
                    f"[PrivTraceAdapter] call PrivTrace: in_trajs={len(in_xy_trajs)}, "
                    f"eps={self._epsilon}, timeout={self._timeout_sec}s, "
                    f"L1_init={l1_init}, L1_thresh={l1_thresh}, "
                    f"L2_init={l2_init}, L2_thresh={l2_thresh}, "
                    f"traj_num_to_generate={traj_num}",
                    flush=True,
                )
        try:
            synth_trajs = run_with_xy_trajs(
                in_xy_trajs,
                dataset_name=self._dataset_name,
                epsilon=float(self._epsilon),
                timeout_sec=self._timeout_sec,
                level1_initial_parameter=l1_init,
                level1_divide_threshold=l1_thresh,
                level2_initial_parameter=l2_init,
                level2_divide_threshold=l2_thresh,
                traj_num_to_generate=traj_num,
            )
        except FileNotFoundError:
            # The vendored API may look for a stale hard-coded filename while
            # its writer uses config.folder_and_file_names.result_file_name.
            if not os.path.isfile(configured_output):
                raise
            synth_trajs = _parse_generated_file(configured_output)
        # 转 DF，traj_id 用全局偏移避免批间重号
        for t_local, traj in enumerate(synth_trajs):
            tid = base_tid + t_local
            t0 = int(rng.integers(1_700_000_000, 1_800_000_000))
            ts_counter = 0
            for p in traj:
                if isinstance(p, (list, tuple)):
                    x = float(p[0]); y = float(p[1]); ts = int(p[2]) if len(p) >= 3 else None
                elif isinstance(p, dict):
                    x = float(p.get("lon") or p.get("x")); y = float(p.get("lat") or p.get("y"))
                    ts = p.get("timestamp"); ts = int(ts) if ts is not None else None
                else:
                    raise ValueError(f"未知点类型: {type(p)}")
                if ts is None:
                    if self._ts_mode == "sequential":
                        ts = t0 + ts_counter; ts_counter += 1
                    else:
                        ts = int(rng.integers(1_700_000_000, 1_800_000_000))
                rows.append({"traj_id": tid, "lat": y, "lon": x, "timestamp": ts})
        base_tid += len(synth_trajs)

      df = pd.DataFrame(rows)
      if df.empty:
        return pd.DataFrame(columns=["traj_id", "lat", "lon", "timestamp"])
      return df[["traj_id","lat","lon","timestamp"]].sort_values(["traj_id","timestamp"]).reset_index(drop=True)
