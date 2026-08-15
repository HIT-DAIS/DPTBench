# dp_traj_bench/privacy/feature_sets/traj_features.py

from __future__ import annotations
import numpy as np
import pandas as pd
from typing import Iterable, List, Tuple, Optional
from sklearn.metrics.pairwise import cosine_similarity


class TrajFeatureSet:
    """
    轻量轨迹特征集（网格直方图 + 固定 bigram 词表 + 参考集KNN密度）。
    使用前必须先调用 fit(reference_df) 来：
      - 确定全局边界与分箱；
      - 固定 top-k cells 与 bigram 词表；
      - 预存参考集的 cell-hist 矩阵（供 KNN 密度计算）。

    关键参数：
      - time_mode: 'auto' | 'off' | 'ref'
          'auto'：参考集有可解析 timestamp 才输出时间特征，否则该块维度为 0（默认）
          'off' ：无论是否有时间戳，都不输出时间特征
          'ref' ：若无时间戳，则在 extract() 中使用参考集总体时间分布填充（保持固定维度）
    """

    def __init__(self,
                 grid_size: Tuple[int, int] = (10, 10),
                 top_k_cells: int = 60,
                 time_bins: int = 24,
                 time_mode: str = "off",
                 enable_bigram: bool = True,
                 bigram_topk: int = 100,
                 enable_knn: bool = True,
                 knn_k_list: Iterable[int] = (1, 5),
                 knn_max_trajs: int = 200,
                 random_state: int = 42):
        # 基本参数
        self.grid_size = tuple(int(x) for x in grid_size)
        self.top_k = int(top_k_cells)

        self.time_bins = int(time_bins)
        assert time_mode in ("auto", "off", "ref")
        self.time_mode = time_mode

        # bigram / knn
        self.enable_bigram = bool(enable_bigram)
        self.bigram_topk = int(bigram_topk)

        self.enable_knn = bool(enable_knn)
        self.knn_k_list = tuple(int(k) for k in knn_k_list)
        self.knn_max_trajs = int(knn_max_trajs)
        self.random_state = int(random_state)

        # 在 fit() 中填充的状态
        self.lat_min: Optional[float] = None
        self.lat_max: Optional[float] = None
        self.lon_min: Optional[float] = None
        self.lon_max: Optional[float] = None
        self._lat_bins: Optional[np.ndarray] = None
        self._lon_bins: Optional[np.ndarray] = None

        self.cell_indices_topk: Optional[np.ndarray] = None

        self.has_time: Optional[bool] = None         # 参考集是否真的有可解析的时间
        self.ref_time_hist: Optional[np.ndarray] = None  # 参考集总体时间分布（time_mode='ref' 时使用）

        self.bigram_vocab: Optional[np.ndarray] = None    # 固定的 pair 词表 (ids)
        self._ref_mats: Optional[np.ndarray] = None       # 参考集轨迹的 cell-hist 矩阵 (R, V)

    # ------------------------- 内部工具 -------------------------

    def _cells_of_points(self, df: pd.DataFrame) -> np.ndarray:
        gx, gy = self.grid_size
        lat_bins = self._lat_bins
        lon_bins = self._lon_bins
        if lat_bins is None or lon_bins is None:
            # 防御：若未 fit，兜底按当前 df 计算分箱
            lat_bins = np.linspace(df['lat'].min(), df['lat'].max(), gx + 1)
            lon_bins = np.linspace(df['lon'].min(), df['lon'].max(), gy + 1)
        lat_idx = np.clip(np.digitize(df['lat'].to_numpy(dtype=float, copy=False), lat_bins) - 1, 0, gx - 1)
        lon_idx = np.clip(np.digitize(df['lon'].to_numpy(dtype=float, copy=False), lon_bins) - 1, 0, gy - 1)
        return lat_idx * gy + lon_idx  # shape (N,)

    def _cell_traj_seqs(self, S: pd.DataFrame) -> List[np.ndarray]:
        """将点级记录切分成每条轨迹的 cell 序列。"""
        cells = self._cells_of_points(S)
        if 'traj_id' in S.columns:
            idx = S['traj_id'].to_numpy(copy=False)
            if len(idx) > 1:
                splits = np.where(idx[1:] != idx[:-1])[0] + 1
            else:
                splits = np.array([], dtype=int)
            seqs = np.split(cells, splits)
        else:
            seqs = [cells]
        # 统一 int32
        return [seq.astype(np.int32, copy=False) for seq in seqs if seq.size > 0]

    def _cell_hist_matrix(self, seqs: List[np.ndarray]) -> np.ndarray:
        """将若干条 cell 序列转换为 (T, V) 直方图矩阵。"""
        gx, gy = self.grid_size
        V = gx * gy
        mats = []
        for s in seqs:
            if s.size == 0:
                mats.append(np.zeros(V, dtype=np.float32))
            else:
                cnt = np.bincount(s, minlength=V).astype(np.float32)
                ssum = cnt.sum()
                mats.append(cnt / ssum if ssum > 0 else cnt)
        if not mats:
            return np.zeros((0, V), dtype=np.float32)
        return np.stack(mats, axis=0)  # (T, V)

    # ------------------------- bigram：固定词表计数 -------------------------

    def _build_bigram_vocab_from_ref(self, reference_df: pd.DataFrame) -> np.ndarray:
        """在 fit() 上的参考集上固定 bigram 词表（按全局频次取 topK）。"""
        if not self.enable_bigram or self.bigram_topk <= 0:
            return np.array([], dtype=np.int64)

        seqs = self._cell_traj_seqs(reference_df)
        gx, gy = self.grid_size
        V = gx * gy

        pair_ids_all = []
        for s in seqs:
            if s.size >= 2:
                a = s[:-1].astype(np.int64)
                b = s[1:].astype(np.int64)
                pair_ids_all.append(a * V + b)
        if not pair_ids_all:
            return np.array([], dtype=np.int64)

        pair_ids_all = np.concatenate(pair_ids_all)
        counts = np.bincount(pair_ids_all)
        keep = min(self.bigram_topk, counts.size)
        vocab = np.argsort(counts)[::-1][:keep].astype(np.int64)
        return vocab

    def _bigram_hist_on_vocab(self, seqs: List[np.ndarray]) -> np.ndarray:
        """在固定词表 self.bigram_vocab 上统计当前样本的 bigram 直方图。"""
        if not self.enable_bigram or self.bigram_vocab is None or self.bigram_vocab.size == 0:
            return np.zeros(0, dtype=np.float32)

        gx, gy = self.grid_size
        V = gx * gy

        # 收集当前样本的所有 pair
        local_pairs = []
        for s in seqs:
            if s.size >= 2:
                a = s[:-1].astype(np.int64)
                b = s[1:].astype(np.int64)
                local_pairs.append(a * V + b)
        if not local_pairs:
            return np.zeros(self.bigram_vocab.size, dtype=np.float32)

        local_pairs = np.concatenate(local_pairs)
        uniq, cnts = np.unique(local_pairs, return_counts=True)
        cnt_map = {int(k): int(v) for k, v in zip(uniq, cnts)}

        vals = np.array([cnt_map.get(int(pid), 0) for pid in self.bigram_vocab], dtype=np.float32)
        ssum = vals.sum()
        return (vals / ssum) if ssum > 0 else vals

    # ------------------------- KNN 密度：对参考集测 -------------------------

    def _knn_to_reference(self, seqs: List[np.ndarray]) -> np.ndarray:
        """将当前样本的 (T,V) 矩阵与参考集 _ref_mats 做余弦相似度，取 top-k 平均。"""
        if not self.enable_knn or self._ref_mats is None or self._ref_mats.shape[0] == 0:
            return np.zeros(len(self.knn_k_list), dtype=np.float32)

        mats = self._cell_hist_matrix(seqs)  # (T, V)
        if mats.shape[0] == 0:
            return np.zeros(len(self.knn_k_list), dtype=np.float32)

        ref = self._ref_mats

        sims = cosine_similarity(mats, ref)  # (T, R')
        feats = []
        for k in self.knn_k_list:
            k = int(k)
            kk = min(k, sims.shape[1])
            if kk <= 0:
                feats.append(0.0)
            else:
                # 对每条轨迹取 top-kk 的平均，再对所有轨迹平均
                part = np.partition(sims, -kk, axis=1)[:, -kk:]
                feats.append(float(part.mean()))
        return np.array(feats, dtype=np.float32)

    # ------------------------- 公共接口 -------------------------

    def fit(self, reference_df: pd.DataFrame) -> None:
        """
        以参考集拟合：
          - 计算全局边界 + 分箱；
          - 固定 top-k cells；
          - 判定时间策略（has_time + ref_time_hist）；
          - 固定 bigram 词表；
          - 预构建参考集的 cell-hist 矩阵（KNN 密度用）。
        """
        if reference_df is None or reference_df.empty:
            raise ValueError("TrajFeatureSet.fit(): reference_df is empty")

        # 1) 边界与分箱
        lat = reference_df['lat'].to_numpy(dtype=float, copy=False)
        lon = reference_df['lon'].to_numpy(dtype=float, copy=False)
        self.lat_min = float(np.nanmin(lat)); self.lat_max = float(np.nanmax(lat))
        self.lon_min = float(np.nanmin(lon)); self.lon_max = float(np.nanmax(lon))
        if self.lat_min == self.lat_max:
            self.lat_max = self.lat_min + 1e-6
        if self.lon_min == self.lon_max:
            self.lon_max = self.lon_min + 1e-6

        gx, gy = self.grid_size
        self._lat_bins = np.linspace(self.lat_min, self.lat_max, gx + 1)
        self._lon_bins = np.linspace(self.lon_min, self.lon_max, gy + 1)

        # 2) 固定 top-k cells（按参考集所有点的出现次数）
        cells = self._cells_of_points(reference_df)
        total_cells = gx * gy
        self.top_k = int(min(self.top_k, total_cells))
        counts = np.bincount(cells, minlength=total_cells)
        self.cell_indices_topk = np.argsort(counts)[::-1][:self.top_k]

        # 3) 时间策略：判定参考集是否存在有效时间戳
        if self.time_mode == "off":
            self.has_time = False
            self.ref_time_hist = None
        else:
            has_ts_col = ('timestamp' in reference_df.columns)
            if has_ts_col:
                ts = pd.to_datetime(reference_df['timestamp'], unit='s', errors='coerce')
                valid = ts.notnull().any()
            else:
                valid = False
            self.has_time = bool(valid)
            if self.has_time:
                hours = ts.dt.hour.to_numpy(dtype=int, copy=False)
                hcounts = np.bincount(hours, minlength=24)[:self.time_bins].astype(np.float32)
                self.ref_time_hist = (hcounts / hcounts.sum()) if hcounts.sum() > 0 else np.zeros(self.time_bins, dtype=np.float32)
            else:
                # 没有有效时间戳：如果 time_mode == 'ref'，用参考集“不可得”的占位（全 0 将在 extract 中用 ref_time_hist 兜底）
                if self.time_mode == "ref":
                    # 用均匀分布作为参考（也可改为 zeros，再以 zeros 表示“未知”，但均匀分布更中性）
                    self.ref_time_hist = np.full(self.time_bins, 1.0 / self.time_bins, dtype=np.float32)
                else:
                    self.ref_time_hist = None

        # 4) bigram 词表固定
        self.bigram_vocab = self._build_bigram_vocab_from_ref(reference_df)

        # 5) 预构建参考集 cell-hist 矩阵
        ref_seqs = self._cell_traj_seqs(reference_df)
        self._ref_mats = self._cell_hist_matrix(ref_seqs)
        if self.knn_max_trajs > 0 and self._ref_mats.shape[0] > self.knn_max_trajs:
            rng = np.random.default_rng(self.random_state)
            selected = rng.choice(
                self._ref_mats.shape[0], size=self.knn_max_trajs, replace=False
            )
            self._ref_mats = self._ref_mats[selected]

    def extract(self, S: pd.DataFrame) -> np.ndarray:
        """对点级 DataFrame（列至少含 lat, lon，可选 traj_id, timestamp）提取一条样本的特征向量。"""
        if self.lat_min is None or self._lat_bins is None:
            raise RuntimeError("TrajFeatureSet.extract(): must call fit(reference_df) first.")

        # ---- 基础统计：轨迹条数与长度分布 ----
        if 'traj_id' in S.columns:
            lengths = S.groupby('traj_id', sort=False).size().to_numpy(dtype=float)
            n_trajs = float(len(lengths))
        else:
            lengths = np.array([float(len(S))], dtype=float)
            n_trajs = 1.0

        if lengths.size == 0:
            lengths = np.array([0.0], dtype=float)

        avg_len = float(lengths.mean())
        std_len = float(lengths.std(ddof=0))

        # ---- top-k cells 直方图（按参考集固定的 important cells）----
        gx, gy = self.grid_size
        V = gx * gy
        cells_all = self._cells_of_points(S)
        cnt_all = np.bincount(cells_all, minlength=V).astype(np.float32)

        if self.cell_indices_topk is None or self.cell_indices_topk.size == 0:
            topk_counts = np.zeros(0, dtype=np.float32)
        else:
            topk_counts = cnt_all[self.cell_indices_topk]
            ssum = topk_counts.sum()
            topk_counts = (topk_counts / ssum) if ssum > 0 else topk_counts

        # ---- 时间直方图（依策略输出或禁用）----
        if self.time_mode == "off":
            time_hist = np.zeros(0, dtype=np.float32)
        elif self.has_time:
            time_hist = np.zeros(self.time_bins, dtype=np.float32)
            if 'timestamp' in S.columns:
                ts = pd.to_datetime(S['timestamp'], unit='s', errors='coerce')
                if ts.notnull().any():
                    hours = ts.dt.hour.to_numpy(dtype=int, copy=False)
                    hcounts = np.bincount(hours, minlength=24)[:self.time_bins].astype(np.float32)
                    ssum = hcounts.sum()
                    if ssum > 0:
                        time_hist = hcounts / ssum
        else:
            # 无有效时间戳：'auto' -> 不输出；'ref' -> 用参考集总体分布（或均匀分布）
            if self.time_mode == "ref" and self.ref_time_hist is not None:
                time_hist = self.ref_time_hist.astype(np.float32, copy=True)
            else:
                time_hist = np.zeros(0, dtype=np.float32)

        base_feat = np.concatenate(
            (
                np.array([n_trajs, avg_len, std_len], dtype=np.float32),
                topk_counts.astype(np.float32, copy=False),
                time_hist
            ),
            axis=0
        )

        # ---- 分布统计（长度分位数、覆盖度、熵、稀有比例等）----
        dist_feat = np.zeros(7, dtype=np.float32)
        try:
            p10 = float(np.percentile(lengths, 10)) if lengths.size > 1 else float(lengths[0])
            p50 = float(np.percentile(lengths, 50))
            p90 = float(np.percentile(lengths, 90)) if lengths.size > 1 else float(lengths[0])

            p = cnt_all / max(1.0, cnt_all.sum())
            cover = float((cnt_all > 0).mean())
            uniq_cells = float((cnt_all > 0).sum())
            ent = float(-np.sum(p[p > 0] * np.log(p[p > 0]))) if p.sum() > 0 else 0.0

            tau = max(1, int(0.001 * max(1, len(cells_all))))
            rare_ratio = float((cnt_all <= tau).mean())

            dist_feat = np.array([p10, p50, p90, uniq_cells, cover, ent, rare_ratio], dtype=np.float32)
        except Exception:
            dist_feat = np.zeros(7, dtype=np.float32)

        # ---- bigram（在固定词表上计数）----
        seqs = self._cell_traj_seqs(S)
        bigram_feat = self._bigram_hist_on_vocab(seqs) if self.enable_bigram else np.zeros(0, dtype=np.float32)

        # ---- KNN 密度（对参考集）----
        knn_feat = self._knn_to_reference(seqs) if self.enable_knn else np.zeros(0, dtype=np.float32)

        # ---- 拼接全部特征 ----
        feat = np.concatenate([base_feat, dist_feat, bigram_feat, knn_feat], axis=0)
        return feat

    # ------------------------- 属性 -------------------------

    @property
    def feature_dim(self) -> int:
        """返回在当前 fit()/配置下，extract() 产生向量的维度。"""
        if self.lat_min is None:
            # 尚未 fit，给出保守估计（时间块在 auto 模式下未知）
            time_dim_est = (self.time_bins if self.time_mode in ("ref",) else 0)
            bigram_dim_est = (self.bigram_topk if self.enable_bigram else 0)
            knn_dim = (len(self.knn_k_list) if self.enable_knn else 0)
            return 3 + int(self.top_k) + time_dim_est + 7 + bigram_dim_est + knn_dim

        time_dim = 0
        if self.time_mode == "ref":
            time_dim = self.time_bins
        elif self.time_mode == "auto":
            time_dim = self.time_bins if self.has_time else 0
        # time_mode == "off" -> 0

        bigram_dim = int(self.bigram_vocab.size) if (self.enable_bigram and self.bigram_vocab is not None) else 0
        knn_dim = len(self.knn_k_list) if self.enable_knn else 0

        return 3 + int(self.top_k) + time_dim + 7 + bigram_dim + knn_dim
class TrajTargetFeatureSet:
    """
    基于 TrajFeatureSet 的 target-aware 特征器。
    对每个目标轨迹 target_traj 单独建一个实例：
      feat(S) = [ base_fs.extract(S), target_related_features(S, target_traj) ]

    target 相关特征示例：
      - max_sim: target 的 cell-hist 与 S 中任意一条轨迹的最大余弦相似度
      - mean_topk_sim: top-k 相似度的平均
      - frac_points_in_target_cells: S 中点落在 target 用过的 cell 的比例
      - frac_trajs_touch_target_cells: S 中至少经过一个 target cell 的轨迹比例
    """

    def __init__(self, base_fs: TrajFeatureSet, target_traj: pd.DataFrame, topk_sim: int = 5):
        self.base_fs = base_fs
        self.topk_sim = int(topk_sim)

        # 预处理 target：用 base_fs 的网格映射到 cell 序列 / 直方图 / cell 集合
        self._prepare_target_repr(target_traj)

    def _prepare_target_repr(self, target_traj: pd.DataFrame):
        import numpy as np

        # target_traj 通常已经有 traj_id 列，如果没有就补一列
        tt = target_traj.copy()
        if "traj_id" not in tt.columns:
            tt["traj_id"] = 0

        # 用 base_fs 的内部工具得到 cell 序列（一般只有一条轨迹）
        seqs = self.base_fs._cell_traj_seqs(tt)
        if not seqs:
            # 极端情况：target 没点
            self.t_seq = np.zeros(0, dtype=np.int32)
            self.t_hist = np.zeros(self.base_fs.grid_size[0]*self.base_fs.grid_size[1], dtype=np.float32)
            self.t_cells = np.zeros(0, dtype=np.int32)
            return

        self.t_seq = seqs[0].astype(np.int32, copy=False)
        gx, gy = self.base_fs.grid_size
        V = gx * gy

        # cell 直方图（归一化）
        cnt = np.bincount(self.t_seq, minlength=V).astype(np.float32)
        ssum = cnt.sum()
        self.t_hist = (cnt / ssum) if ssum > 0 else cnt

        # target cell 集合
        self.t_cells = np.unique(self.t_seq)

    def _target_related_features(self, S: pd.DataFrame) -> np.ndarray:
        import numpy as np
        from sklearn.metrics.pairwise import cosine_similarity

        gx, gy = self.base_fs.grid_size
        V = gx * gy

        # 1) S 中每条轨迹的 cell-hist，算和 target 的相似度
        seqs_S = self.base_fs._cell_traj_seqs(S)
        if seqs_S:
            mats_S = self.base_fs._cell_hist_matrix(seqs_S)   # (T, V)
            sims = cosine_similarity(self.t_hist.reshape(1, -1), mats_S)[0]  # (T,)
            max_sim = float(sims.max())
            k = min(self.topk_sim, sims.shape[0])
            mean_topk_sim = float(np.sort(sims)[-k:].mean()) if k > 0 else 0.0
        else:
            max_sim = 0.0
            mean_topk_sim = 0.0

        # 2) S 中所有点落在 target cell 的比例
        cells_all = self.base_fs._cells_of_points(S) if len(S) > 0 else np.zeros(0, dtype=np.int32)
        if cells_all.size > 0 and self.t_cells.size > 0:
            mask = np.isin(cells_all, self.t_cells)
            frac_points_in_target_cells = float(mask.mean())
        else:
            frac_points_in_target_cells = 0.0

        # 3) 至少经过一个 target cell 的轨迹比例
        if seqs_S and self.t_cells.size > 0:
            traj_touch = []
            t_set = set(int(c) for c in self.t_cells.tolist())
            for s in seqs_S:
                # 是否和 target cell 有交集
                if any((c in t_set) for c in np.unique(s)):
                    traj_touch.append(1.0)
                else:
                    traj_touch.append(0.0)
            frac_trajs_touch_target_cells = float(np.mean(traj_touch)) if traj_touch else 0.0
        else:
            frac_trajs_touch_target_cells = 0.0

        # 可以按需再加一些别的 target-aware 特征，这里先 4 维
        return np.array(
            [max_sim, mean_topk_sim, frac_points_in_target_cells, frac_trajs_touch_target_cells],
            dtype=np.float32
        )

    def extract(self, S: pd.DataFrame) -> np.ndarray:
        """
        对一个合成数据集 S（点级 DataFrame）提特征：
          feat(S) = [ base_feat(S), target_related_feat(S) ]
        """
        import numpy as np

        base_feat = self.base_fs.extract(S)  # 原来的全局统计
        tgt_feat = self._target_related_features(S)
        return np.concatenate([base_feat, tgt_feat], axis=0)

    @property
    def feature_dim(self) -> int:
        # base_fs 的 feature_dim + 4 个 target-aware 维度
        return int(self.base_fs.feature_dim) + 4
