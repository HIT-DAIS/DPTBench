from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Tuple

import math
import numpy as np

from ..spatial.grid import Grid
from ..spatial.cell import Cell
from ..spatial.grid_trajectory import GridTrajectory
from ..utils.random_utils import RNG


class _UniformIntegerDist:
    def __init__(self, low: int, high: int):
        self.low = low
        self.high = high

    def sample(self, rng: RNG) -> int:
        if self.high <= self.low:
            return self.low
        return rng.randint(self.low, self.high)


class _GeometricDist:
    """
    返回 support {0,1,2,...} 上的几何分布样本
    """
    def __init__(self, p: float):
        self.p = max(min(p, 1.0), 1e-12)

    def sample(self, rng: RNG) -> int:
        u = max(rng.random(), 1e-12)
        # P(X=k)=(1-p)^k p, k>=0
        return int(math.floor(math.log(u) / math.log(1.0 - self.p))) if self.p < 1.0 else 0


class _PoissonDist:
    def __init__(self, lam: float):
        self.lam = max(lam, 1e-12)

    def sample(self, rng: RNG) -> int:
        # Knuth algorithm
        L = math.exp(-self.lam)
        k = 0
        p = 1.0
        while p > L:
            k += 1
            p *= rng.random()
        return k - 1


def _emd_1d(a: List[float], b: List[float]) -> float:
    """
    简单 1D EMD：累计分布差值绝对值求和
    """
    if len(a) != len(b):
        raise ValueError("EMD inputs must have same length.")
    ca = 0.0
    cb = 0.0
    total = 0.0
    for x, y in zip(a, b):
        ca += x
        cb += y
        total += abs(ca - cb)
    return total


class LengthDistribution:
    """
    对应 LengthDistribution.java
    为每个 (startCell, endCell) 建立 extra-length 分布。
    """

    def __init__(
        self,
        inputDB: List[GridTrajectory],
        grid: Grid,
        eps: float,
        seed: int | None = None,
        keep_dp_median_stub: bool = True,
    ):
        self.grid = grid
        self.cells = grid.getCells()
        self.distributions: Dict[Tuple[int, int], object] = {}
        self.maxExtraLengthAllowed: Dict[Tuple[int, int], int] = {}
        self.keep_dp_median_stub = keep_dp_median_stub

        grouped: Dict[Tuple[int, int], List[int]] = defaultdict(list)

        for traj in inputDB:
            cellsOfTraj = traj.getCells()
            startCell = cellsOfTraj[0]
            endCell = cellsOfTraj[-1]
            i = self.cells.index(startCell)
            j = self.cells.index(endCell)

            minCellCount = grid.findShortestLengthBetween(startCell, endCell)
            extra = len(cellsOfTraj) - minCellCount
            grouped[(i, j)].append(extra)

        np_rng = np.random.default_rng(seed)
        scale_cache = {}

        for i in range(len(self.cells)):
            for j in range(len(self.cells)):
                key = (i, j)
                subset = grouped.get(key, [])

                if len(subset) == 0 or max(subset, default=0) == 0:
                    self.distributions[key] = _UniformIntegerDist(0, 0)
                    self.maxExtraLengthAllowed[key] = 0
                    continue

                MAX = max(subset)
                SUM = float(sum(subset))
                COUNT = len(subset)

                if eps > 0:
                    scale = MAX / eps
                else:
                    scale = 1e12

                noisySum = SUM + np_rng.laplace(0.0, scale)
                dpMean = noisySum / COUNT if COUNT > 0 else 0.0
                if dpMean < 0:
                    dpMean = 0.0

                # 与 Java 一样，dpMedian 实际不进入最终决策；这里只保留接口含义
                if self.keep_dp_median_stub:
                    _ = self.findDPmedian(subset, MAX, eps, np_rng)

                observed = [0.0 for _ in range(MAX + 1)]
                for v in subset:
                    if 0 <= v <= MAX:
                        observed[v] += 1.0
                obs_sum = sum(observed)
                if obs_sum > 0:
                    observed = [x / obs_sum for x in observed]

                uniformExpected = [1.0 / (MAX + 1) for _ in range(MAX + 1)]

                if dpMean < 1:
                    geomP = 1.0
                else:
                    geomP = 1.0 / dpMean
                    geomP = min(max(geomP, 1e-12), 1.0)

                geometricExpected = []
                norm_g = 0.0
                for k in range(MAX + 1):
                    val = ((1.0 - geomP) ** k) * geomP
                    geometricExpected.append(val)
                    norm_g += val
                if norm_g > 0:
                    geometricExpected = [x / norm_g for x in geometricExpected]

                lam = dpMean if dpMean > 0 else 0.1
                poissonExpected = []
                norm_p = 0.0
                for k in range(MAX + 1):
                    val = math.exp(-lam) * (lam ** k) / math.factorial(k)
                    poissonExpected.append(val)
                    norm_p += val
                if norm_p > 0:
                    poissonExpected = [x / norm_p for x in poissonExpected]

                uniformEMD = _emd_1d(uniformExpected, observed)
                geometricEMD = _emd_1d(geometricExpected, observed)
                poissonEMD = _emd_1d(poissonExpected, observed)

                if uniformEMD <= geometricEMD and uniformEMD <= poissonEMD:
                    chosen = _UniformIntegerDist(0, MAX)
                elif geometricEMD <= uniformEMD and geometricEMD <= poissonEMD:
                    chosen = _GeometricDist(geomP)
                else:
                    chosen = _PoissonDist(lam)

                self.distributions[key] = chosen
                self.maxExtraLengthAllowed[key] = int(round(MAX * 1.3))

    def findDPmedian(self, subset: List[int], MAX: int, eps: float, np_rng) -> float:
        """
        Java 里该值算了但最终没进入分布选择。
        这里保留近似版本，便于源码级结构对齐。
        """
        if len(subset) == 0:
            return 0.0
        sorted_vals = sorted(subset)
        target_rank = len(sorted_vals) / 2.0

        candidates = list(range(MAX + 1))
        scores = []
        for c in candidates:
            rank = 0
            for v in sorted_vals:
                if v <= c:
                    rank += 1
            score = -abs(rank - target_rank)
            scores.append(score)

        if eps <= 0:
            return float(candidates[len(candidates) // 2])

        scaled = np.array(scores, dtype=float)
        scaled = scaled - scaled.max()
        weights = np.exp((eps / 2.0) * scaled)
        weights_sum = weights.sum()
        if weights_sum <= 0:
            return float(candidates[len(candidates) // 2])

        probs = weights / weights_sum
        idx = np_rng.choice(len(candidates), p=probs)
        return float(candidates[idx])

    def getLengthSample(self, startCell: Cell, endCell: Cell, rng: RNG | None = None) -> int:
        rng = rng or RNG()
        i = self.cells.index(startCell)
        j = self.cells.index(endCell)
        key = (i, j)

        dist = self.distributions[key]
        sampled = dist.sample(rng)
        maxAllowed = self.maxExtraLengthAllowed[key]
        if sampled > maxAllowed:
            sampled = maxAllowed
        if sampled < 0:
            sampled = 0
        return int(sampled)