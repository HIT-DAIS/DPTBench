# dp_traj_bench/generators/base_adapter.py
from abc import ABC, abstractmethod
import pandas as pd
from typing import Any, Dict

class BaseGeneratorAdapter(ABC):
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self._is_fitted = False

    @abstractmethod
    def fit(self, train_df: pd.DataFrame):
        pass

    @abstractmethod
    def sample(self, m: int) -> pd.DataFrame:
        pass

    def generate(self, dataset: pd.DataFrame, epsilon: float, seed: int = 123) -> pd.DataFrame:
        """Compatibility entry point used by the benchmark runner."""
        self.config["epsilon"] = epsilon
        self.config["seed"] = seed
        self.fit(dataset)
        id_col = "traj_id" if "traj_id" in dataset.columns else "user_id"
        return self.sample(int(dataset[id_col].nunique()))
