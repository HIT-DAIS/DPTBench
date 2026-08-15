"""Extensible membership-inference attack models.

An attack consumes the fixed-size feature matrices produced by the benchmark.
It does not generate IN/OUT worlds itself, which keeps the evaluation game
identical across attacks and trajectory generators.
"""

from __future__ import annotations

from typing import Callable, Protocol

import numpy as np
from sklearn.ensemble import RandomForestClassifier


class MIAttacker(Protocol):
    """Minimal interface implemented by a membership-inference attacker."""

    def fit(self, features: np.ndarray, labels: np.ndarray) -> None: ...

    def score(self, features: np.ndarray) -> np.ndarray:
        """Return one continuous membership score per row; larger means IN."""
        ...


MIAttackFactory = Callable[..., MIAttacker]
_REGISTRY: dict[str, MIAttackFactory] = {}


def register_mia_attack(name: str, factory: MIAttackFactory, *, replace: bool = False) -> None:
    """Register an attack factory.

    Factories receive ``seed``, ``n_estimators`` and the keys supplied through
    ``attack_params``. External attacks may accept or ignore the common values.
    """
    normalized = name.strip().lower()
    if not normalized:
        raise ValueError("MIA attack name cannot be empty")
    if normalized in _REGISTRY and not replace:
        raise ValueError(f"MIA attack {normalized!r} is already registered")
    _REGISTRY[normalized] = factory


def available_mia_attacks() -> tuple[str, ...]:
    return tuple(sorted(_REGISTRY))


def create_mia_attack(name: str, **config) -> MIAttacker:
    normalized = name.strip().lower()
    try:
        factory = _REGISTRY[normalized]
    except KeyError as exc:
        choices = ", ".join(available_mia_attacks()) or "none"
        raise ValueError(f"Unknown MIA attack {name!r}; registered attacks: {choices}") from exc
    attacker = factory(**config)
    if not callable(getattr(attacker, "fit", None)) or not callable(getattr(attacker, "score", None)):
        raise TypeError("MIA attack must implement fit(features, labels) and score(features)")
    return attacker


class ShadowRandomForestMIA:
    """The original shadow-model random-forest attack."""

    def __init__(self, *, seed: int = 42, n_estimators: int = 200, **_):
        self.model = RandomForestClassifier(
            n_estimators=n_estimators, random_state=seed, n_jobs=-1
        )

    def fit(self, features: np.ndarray, labels: np.ndarray) -> None:
        self.model.fit(features, labels)

    def score(self, features: np.ndarray) -> np.ndarray:
        member_column = list(self.model.classes_).index(1)
        return self.model.predict_proba(features)[:, member_column]


register_mia_attack("shadow-rf", ShadowRandomForestMIA)
