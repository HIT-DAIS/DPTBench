from __future__ import annotations

from typing import List

import numpy as np

from ..spatial.grid import Grid
from ..spatial.cell import Cell
from ..spatial.grid_trajectory import GridTrajectory
from ..utils.random_utils import RNG


class TripDistribution:
    """
    对应 Java 的单层版本 TripDistribution.java
    """

    def __init__(
        self,
        inputDB: List[GridTrajectory],
        grid: Grid,
        privBudget: float,
        seed: int | None = None,
        strictTripZeroSum: bool = True,
    ):
        self.cellList = grid.getCells()
        self.tripProbabilities: List[List[float]] = [
            [0.0 for _ in self.cellList] for _ in self.cellList
        ]

        n = len(self.cellList)
        tripCounts = [[0 for _ in range(n)] for _ in range(n)]

        for traj in inputDB:
            cells = traj.getCells()
            startCell = cells[0]
            endCell = cells[-1]
            i = self.cellList.index(startCell)
            j = self.cellList.index(endCell)
            tripCounts[i][j] += 1

        rng = np.random.default_rng(seed)
        scale = 1.0 / privBudget if privBudget > 0 else 1e12

        noisyNoTraj = 0
        for i in range(n):
            for j in range(n):
                noisyCount = tripCounts[i][j] + rng.laplace(0.0, scale)
                if noisyCount < 0:
                    noisyCount = 0.0
                tripCounts[i][j] = int(round(noisyCount))
                noisyNoTraj += tripCounts[i][j]

        if noisyNoTraj == 0:
            if strictTripZeroSum:
                # 严格模式下保持零矩阵，尽量贴近源码不加修复
                self.tripProbabilities = [[0.0 for _ in range(n)] for _ in range(n)]
            else:
                # 修正版：退化为均匀分布
                uniform = 1.0 / (n * n)
                self.tripProbabilities = [[uniform for _ in range(n)] for _ in range(n)]
        else:
            for i in range(n):
                for j in range(n):
                    self.tripProbabilities[i][j] = tripCounts[i][j] / noisyNoTraj

    def sampleStartEndCells(self, rng: RNG | None = None) -> List[Cell]:
        rng = rng or RNG()
        randVal = rng.random()
        seen = 0.0
        n = len(self.cellList)

        for i in range(n):
            for j in range(n):
                seen += self.tripProbabilities[i][j]
                if seen >= randVal:
                    return [self.cellList[i], self.cellList[j]]

        # fallback
        return [self.cellList[-1], self.cellList[-1]]

    def getTripProbsAsList(self) -> List[float]:
        tbr: List[float] = []
        n = len(self.cellList)
        for i in range(n):
            for j in range(n):
                tbr.append(self.tripProbabilities[i][j])
        return tbr