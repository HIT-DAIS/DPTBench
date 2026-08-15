# dp_traj_bench/privacy/synthetic_attacks/lia_classifier.py
# -*- coding: utf-8 -*-

from __future__ import annotations
from typing import List, Tuple, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from .attack_models.attack_model import PrivacyAttack  # 按你项目实际路径调整


class LIAttackClassifier(PrivacyAttack):
    """
    论文对齐 LIA（Location Inference Attack）classifier，接口风格对齐 MIAttackClassifier：
      - train(DX) ：拿到一个发布数据 DX 后训练一个 destination predictor（Case2）
      - attack(datasets, target=partial)：对每个 DX 先 linkage（Case1），失败则 train+predict（Case2）
    输出：destination cell_id（整数，多分类标签）
    """

    def __init__(
        self,
        Distinguisher,
        metadata: Optional[dict] = None,
        grid_size: Tuple[int, int] = (13, 13),
        prefix_len: int = 8,
        bounds: Optional[Tuple[float, float, float, float]] = None,
        seed: int = 0,

        # ===== Feature config (MIA-like) =====
        feature_mode: str = "stats",     # "stats" | "seq"
        use_bigram_hash: bool = True,
        bigram_hash_dim: int = 512,
        include_last_cell: bool = True,
        include_length: bool = True,

        # seq mode only
        max_len_feat: int = 15,
    ):
        self.Distinguisher = Distinguisher
        self.metadata = metadata

        self.grid_size = grid_size
        self.prefix_len = prefix_len
        self.bounds = bounds
        self.seed = seed

        # feature config
        assert feature_mode in ("stats", "seq")
        self.feature_mode = feature_mode
        self.use_bigram_hash = use_bigram_hash
        self.bigram_hash_dim = int(bigram_hash_dim)
        self.include_last_cell = include_last_cell
        self.include_length = include_length
        self.max_len_feat = int(max_len_feat)

        self.trained = False
        self.__name__ = f"{self.Distinguisher.__class__.__name__}_LIA_{self.feature_mode}"

    # --------- 统一网格边界（必须在外层先固定好）---------
    def set_bounds(self, bounds: Tuple[float, float, float, float]):
        self.bounds = bounds

    # --------- 点级 DF -> 轨迹 list ---------
    @staticmethod
    def _prepare_trajs(points_df: pd.DataFrame) -> List[pd.DataFrame]:
        return [g.reset_index(drop=True) for _, g in points_df.groupby("traj_id", sort=False)]

    # --------- 网格离散化 ---------
    def _grid_encode_points(self, df: pd.DataFrame) -> np.ndarray:
        assert self.bounds is not None, "LIA bounds 未设置：请先 set_bounds()/fit_bounds"
        Gx, Gy = self.grid_size
        min_lon, max_lon, min_lat, max_lat = self.bounds

        lons = df["lon"].to_numpy()
        lats = df["lat"].to_numpy()

        xs = (lons - min_lon) / (max_lon - min_lon + 1e-9)
        ys = (lats - min_lat) / (max_lat - min_lat + 1e-9)

        # 防止刚好落到 max 边界导致 ix==Gx
        xs = np.clip(xs, 0.0, 0.999999)
        ys = np.clip(ys, 0.0, 0.999999)

        ix = np.clip((xs * Gx).astype(np.int32), 0, Gx - 1)
        iy = np.clip((ys * Gy).astype(np.int32), 0, Gy - 1)
        return ix * Gy + iy

    # --------- destination 作为敏感位置 ---------
    @staticmethod
    def _mask_destination(traj_df: pd.DataFrame) -> Tuple[pd.DataFrame, Tuple[float, float]]:
        if len(traj_df) < 2:
            return traj_df.copy(), (float("nan"), float("nan"))
        dest = (float(traj_df["lon"].iloc[-1]), float(traj_df["lat"].iloc[-1]))
        partial = traj_df.iloc[:-1].copy().reset_index(drop=True)
        return partial, dest

    def _dest_to_cell(self, dest_lonlat: Tuple[float, float]) -> int:
        lon, lat = dest_lonlat
        if not np.isfinite(lon) or not np.isfinite(lat):
            return -1
        tmp = pd.DataFrame({"lon": [lon], "lat": [lat], "timestamp": [0]})
        return int(self._grid_encode_points(tmp)[0])

    # =========================================================
    # Feature extraction
    # =========================================================
    def _partial_to_feat_seq(self, partial_df: pd.DataFrame) -> np.ndarray:
        """
        baseline（你原来的）：固定长度 cell 序列（padding -1）
        """
        seq = self._grid_encode_points(partial_df).tolist()
        L = self.max_len_feat
        seq = seq[:L]
        if len(seq) < L:
            seq += [-1] * (L - len(seq))
        return np.asarray(seq, dtype=np.int32)

    def _partial_to_feat_stats(self, partial_df: pd.DataFrame) -> np.ndarray:
        """
        MIA-like（推荐）：prefix 的统计 footprint
          - cell histogram (C = Gx*Gy) 归一化
          - optional bigram hashing (dim = bigram_hash_dim) 归一化
          - optional last_cell / length
        输出 float32
        """
        Gx, Gy = self.grid_size
        C = Gx * Gy

        if len(partial_df) == 0:
            hist = np.zeros(C, dtype=np.float32)
            feats = [hist]
            if self.use_bigram_hash:
                feats.append(np.zeros(self.bigram_hash_dim, dtype=np.float32))
            if self.include_last_cell:
                feats.append(np.array([-1.0], dtype=np.float32))
            if self.include_length:
                feats.append(np.array([0.0], dtype=np.float32))
            return np.concatenate(feats, axis=0)

        cells = self._grid_encode_points(partial_df)

        # cell histogram
        hist = np.bincount(cells, minlength=C).astype(np.float32)
        s = hist.sum()
        if s > 0:
            hist /= s
        feats = [hist]

        # bigram hashing
        if self.use_bigram_hash:
            bh = np.zeros(self.bigram_hash_dim, dtype=np.float32)
            if len(cells) >= 2:
                a = cells[:-1].astype(np.int64)
                b = cells[1:].astype(np.int64)
                h = (a * 1315423911 + b * 2654435761) % self.bigram_hash_dim
                for idx in h:
                    bh[int(idx)] += 1.0
                if bh.sum() > 0:
                    bh /= bh.sum()
            feats.append(bh)

        if self.include_last_cell:
            feats.append(np.array([float(cells[-1])], dtype=np.float32))

        if self.include_length:
            feats.append(np.array([float(len(cells))], dtype=np.float32))

        return np.concatenate(feats, axis=0)

    def _featurize_partial(self, partial_df: pd.DataFrame) -> np.ndarray:
        """
        统一入口：根据 feature_mode 选择特征
        """
        if self.feature_mode == "seq":
            return self._partial_to_feat_seq(partial_df).astype(np.float32)
        else:
            return self._partial_to_feat_stats(partial_df)

    # --------- Case 1: linkage（唯一匹配则完美恢复）---------
    def _try_linkage_unique(self, DX_trajs: List[pd.DataFrame], target_partial: pd.DataFrame) -> Optional[pd.DataFrame]:
        if len(target_partial) < 1:
            return None

        L = min(self.prefix_len, len(target_partial))
        key = tuple(self._grid_encode_points(target_partial.iloc[:L]).tolist())

        hit = None
        hits = 0
        for t in DX_trajs:
            if len(t) < L:
                continue
            k2 = tuple(self._grid_encode_points(t.iloc[:L]).tolist())
            if k2 == key:
                hits += 1
                if hits == 1:
                    hit = t
                else:
                    return None
        return hit

    # --------- Case 2: supervised（对 DX 训练 predictor）---------
    def train(self, DX_points_df: pd.DataFrame) -> bool:
        """
        对单个 DX 训练一个 destination predictor（多分类）。
        返回：是否训练成功
        """
        assert self.bounds is not None, "LIA bounds 未设置"

        # 每次训练都重置一个新模型，避免跨 DX 污染（对齐论文“拿到 DX 后训练”）
        self.Distinguisher = self._clone_model(self.Distinguisher)

        DX_trajs = self._prepare_trajs(DX_points_df)
        X, y = [], []

        for t in DX_trajs:
            partial, dest = self._mask_destination(t)
            lab = self._dest_to_cell(dest)
            if lab < 0:
                continue
            X.append(self._featurize_partial(partial))
            y.append(lab)

        if len(X) < 10:
            self.trained = False
            return False

        X = np.stack(X, axis=0).astype(np.float32)
        y = np.asarray(y, dtype=np.int32)

        self.Distinguisher.fit(X, y)
        self.trained = True
        return True

    def attack(self, datasets: List[pd.DataFrame], attemptLinkage: bool = False, target: Optional[pd.DataFrame] = None):
        """
        与 MIA 对齐：
          - datasets: list of DX（点级 DF）
          - target:   目标 partial trajectory（点级 DF）
        输出 guesses: list[int]（dest cell_id）
        """
        assert target is not None, "LIA attack 需要 target=目标 partial trajectory（点级 DF）"
        assert self.bounds is not None, "LIA bounds 未设置"

        guesses = []
        for DX_points_df in datasets:
            DX_trajs = self._prepare_trajs(DX_points_df)

            # Case 1 linkage
            if attemptLinkage:
                linked = self._try_linkage_unique(DX_trajs, target)
                if linked is not None:
                    _, dest = self._mask_destination(linked)
                    guesses.append(int(self._dest_to_cell(dest)))
                    continue

            # Case 2 supervised
            ok = self.train(DX_points_df)
            if not ok:
                # 训练失败：从全 cell 空间随机猜
                num_classes = self.grid_size[0] * self.grid_size[1]
                guesses.append(int(np.random.randint(num_classes)))
                continue

            feat = self._featurize_partial(target).reshape(1, -1).astype(np.float32)
            pred = int(self.Distinguisher.predict(feat)[0])
            guesses.append(pred)

        return guesses

    def get_confidence(self, datasets: List[pd.DataFrame], secret: List[int], target: Optional[pd.DataFrame] = None):
        """
        与 MIA 对齐的 get_confidence():
        - datasets: list of DX (点级 DF)
        - secret:   list[int]，每个元素是“真实 label”（destination cell_id）
        - target:   目标 partial trajectory（点级 DF）
        返回：list[float]，每个数据集上“预测为真实 label 的概率”
        """
        assert target is not None, "get_confidence 需要 target=目标 partial trajectory（点级 DF）"
        assert len(datasets) == len(secret), "datasets 与 secret 长度必须一致"
        assert self.bounds is not None, "bounds 未设置"

        confs = []
        for DX_points_df, true_lab in zip(datasets, secret):
            # linkage -> 1/0
            linked = None
            if True:
                try:
                    DX_trajs = self._prepare_trajs(DX_points_df)
                    linked = self._try_linkage_unique(DX_trajs, target)
                except Exception:
                    linked = None

            if linked is not None:
                _, dest = self._mask_destination(linked)
                pred = int(self._dest_to_cell(dest))
                confs.append(1.0 if pred == int(true_lab) else 0.0)
                continue

            ok = self.train(DX_points_df)
            if not ok or not hasattr(self.Distinguisher, "predict_proba"):
                confs.append(0.0)
                continue

            feat = self._featurize_partial(target).reshape(1, -1).astype(np.float32)
            proba = self.Distinguisher.predict_proba(feat)[0]
            classes = list(getattr(self.Distinguisher, "classes_", []))
            if int(true_lab) in classes:
                idx = classes.index(int(true_lab))
                confs.append(float(proba[idx]))
            else:
                confs.append(0.0)

        return confs

    @staticmethod
    def _clone_model(model):
        """
        最小克隆：保证每次 DX 训练是“新模型对象”。
        """
        cls = model.__class__
        params = model.get_params(deep=True) if hasattr(model, "get_params") else {}
        return cls(**params)


class LIAttackClassifierRandomForest(LIAttackClassifier):
    def __init__(
        self,
        metadata: Optional[dict] = None,
        grid_size: Tuple[int, int] = (13, 13),
        prefix_len: int = 8,
        bounds: Optional[Tuple[float, float, float, float]] = None,
        seed: int = 0,
        n_estimators: int = 300,

        # feature config
        feature_mode: str = "stats",
        use_bigram_hash: bool = True,
        bigram_hash_dim: int = 512,
        include_last_cell: bool = True,
        include_length: bool = True,

        # seq mode only
        max_len_feat: int = 15,
    ):
        rf = RandomForestClassifier(n_estimators=n_estimators, random_state=seed, n_jobs=-1)
        super().__init__(
            Distinguisher=rf,
            metadata=metadata,
            grid_size=grid_size,
            prefix_len=prefix_len,
            max_len_feat=max_len_feat,
            bounds=bounds,
            seed=seed,

            feature_mode=feature_mode,
            use_bigram_hash=use_bigram_hash,
            bigram_hash_dim=bigram_hash_dim,
            include_last_cell=include_last_cell,
            include_length=include_length,
        )
