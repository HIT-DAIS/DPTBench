# dp_traj_bench/generators/privtrace/genmodel_wrapper.py
import pandas as pd

class PrivTraceGenModel:
    """
    将 PrivTraceAdapter 包装成 generate_mia_shadow_data 期望的接口：
    - datatype = list（轨迹级）
    - fit(rawA_list): list[DataFrame] -> concat 并补齐 user_id -> adapter.fit
    - generate_samples(m): -> DataFrame（含 m 条合成轨迹的所有点，带 traj_id）
    """
    datatype = list
    multiprocess = False

    def __init__(self, adapter_cls, adapter_cfg=None):
        self.adapter_cls = adapter_cls
        self.adapter_cfg = (adapter_cfg or {}).copy()
        self.adapter = None

    @staticmethod
    def _concat_trajs_as_users(trajs, user_id_col="user_id"):
        """
        将 list[traj_df] 拼为点级 DataFrame，并赋予 user_id（= 轨迹序号）
        要求轨迹 df 至少有: lat, lon, timestamp；若已有 user_id 会被覆盖为轨迹编号。
        """
        parts = []
        for uid, tdf in enumerate(trajs):
            tdf = tdf.copy()
            # 标准化列名（若你的轨迹 df 本就用 lat/lon/timestamp，可直接通过）
            need = {"lat", "lon", "timestamp"}
            if not need.issubset(tdf.columns):
                raise ValueError(f"轨迹DF缺少列 {need - set(tdf.columns)}")
            tdf[user_id_col] = uid
            parts.append(tdf[["lat", "lon", "timestamp", user_id_col]])
        df = pd.concat(parts, ignore_index=True)
        return df

    def fit(self, rawA):
        """
        rawA: list[DataFrame]（每条轨迹一个 DF）
        """
        if isinstance(rawA, pd.DataFrame):
            # 允许点级 DF 直传（必须含 user_id）
            if "user_id" not in rawA.columns:
                raise ValueError("当以 DataFrame 传入 rawA 时，必须包含 user_id 列供 PrivTraceAdapter 使用。")
            train_df = rawA.reset_index(drop=True)
        else:
            train_df = self._concat_trajs_as_users(rawA, user_id_col="user_id")

        # 每次 fit 都创建独立 adapter（避免状态共享/并行问题）
        self.adapter = self.adapter_cls(config=self.adapter_cfg.copy())
        self.adapter.fit(train_df)

    def generate_samples(self, num_trajs: int) -> pd.DataFrame:
        """
        生成 num_trajs 条合成轨迹，返回点级 DataFrame（含 traj_id, lat, lon, timestamp）
        """
        if self.adapter is None:
            raise RuntimeError("Call fit() before generate_samples().")
        synth_df = self.adapter.sample(num_trajs)
        need_cols = {"traj_id", "lat", "lon", "timestamp"}
        if not need_cols.issubset(synth_df.columns):
            raise ValueError(f"adapter.sample 返回缺少列: {need_cols - set(synth_df.columns)}")
        return synth_df.sort_values(["traj_id", "timestamp"]).reset_index(drop=True)
