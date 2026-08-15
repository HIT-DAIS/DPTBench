# dp_traj_bench/privacy/synthetic_attacks/attack_models/attack_model.py
from abc import ABC, abstractmethod

class PrivacyAttack(ABC):
    """最小基类，兼容 Synthetic-Data 攻击接口"""
    __name__ = "PrivacyAttack"

    @abstractmethod
    def train(self, X, y):
        ...

    @abstractmethod
    def attack(self, datasets, attemptLinkage: bool = False, target=None):
        ...

    @abstractmethod
    def get_confidence(self, synT, secret):
        ...
