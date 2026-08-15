from __future__ import annotations

import random
from typing import Sequence, Optional, List


class RNG:
    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)

    def random(self) -> float:
        return self._rng.random()

    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)

    def choice(self, seq: Sequence):
        if not seq:
            raise ValueError("Cannot choose from an empty sequence.")
        return self._rng.choice(seq)

    def uniform(self, a: float, b: float) -> float:
        return self._rng.uniform(a, b)

    def categorical(self, probs: Sequence[float]) -> int:
        if len(probs) == 0:
            raise ValueError("Empty probability vector.")
        s = sum(probs)
        if s <= 0:
            raise ValueError("Probability sum must be positive.")
        u = self.random()
        acc = 0.0
        for i, p in enumerate(probs):
            acc += p / s
            if acc >= u:
                return i
        return len(probs) - 1