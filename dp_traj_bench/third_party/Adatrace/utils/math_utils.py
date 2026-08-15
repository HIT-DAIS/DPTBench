from __future__ import annotations

import math
from typing import List


def euclidean_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x1 - x2
    dy = y1 - y2
    return math.sqrt(dx * dx + dy * dy)


def matrix_multiply(a: List[List[float]], b: List[List[float]]) -> List[List[float]]:
    m1 = len(a)
    n1 = len(a[0])
    m2 = len(b)
    n2 = len(b[0])
    if n1 != m2:
        raise ValueError("Illegal matrix dimensions for multiplication.")

    c = [[0.0 for _ in range(n2)] for _ in range(m1)]
    for i in range(m1):
        for j in range(n2):
            s = 0.0
            for k in range(n1):
                s += a[i][k] * b[k][j]
            c[i][j] = s
    return c


def normalize_prob_list(probs: List[float]) -> List[float]:
    s = sum(probs)
    if s <= 0:
        return [0.0 for _ in probs]
    return [p / s for p in probs]