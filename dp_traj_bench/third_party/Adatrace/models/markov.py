from __future__ import annotations

from typing import List

import numpy as np

from ..spatial.grid import Grid
from ..spatial.cell import Cell
from ..spatial.grid_trajectory import GridTrajectory
from ..utils.math_utils import matrix_multiply


def getMarkovList(trajs: List[GridTrajectory], g: Grid) -> List[float]:
    cells = g.getCells()
    actualCounts = [[0.0 for _ in cells] for _ in cells]
    sumAll = 0.0

    for t in trajs:
        trajCells = t.getCells()
        for i in range(len(trajCells) - 1):
            thisCell = trajCells[i]
            nextCell = trajCells[i + 1]
            thisCellIndex = cells.index(thisCell)
            nextCellIndex = cells.index(nextCell)
            actualCounts[thisCellIndex][nextCellIndex] += 1.0
            sumAll += 1.0

    if sumAll <= 0:
        return [0.0 for _ in range(len(cells) * len(cells))]

    tbr: List[float] = []
    for i in range(len(cells)):
        for j in range(len(cells)):
            tbr.append(actualCounts[i][j] / sumAll)
    return tbr


def extractMarkovProbs(
    origDBgrid: List[GridTrajectory],
    g: Grid,
    privacyBudget: float,
    seed: int | None = None,
) -> List[List[float]]:
    """
    对应 Main.extractMarkovProbs()
    """
    rng = np.random.default_rng(seed)
    cells = g.getCells()
    n = len(cells)

    actualCounts = [[0.0 for _ in range(n)] for _ in range(n)]

    for t in origDBgrid:
        trajCells = t.getCells()
        if len(trajCells) <= 1:
            continue
        for i in range(len(trajCells) - 1):
            thisCell = trajCells[i]
            nextCell = trajCells[i + 1]
            thisCellIndex = cells.index(thisCell)
            nextCellIndex = cells.index(nextCell)
            actualCounts[thisCellIndex][nextCellIndex] += 1.0 / (len(trajCells) - 1)

    noisyCounts = [[0.0 for _ in range(n)] for _ in range(n)]
    scale = 1.0 / privacyBudget if privacyBudget > 0 else 1e12

    for i in range(n):
        for j in range(n):
            newval = actualCounts[i][j] + rng.laplace(0.0, scale)
            ijAdjacent = g.areAdjacent(cells[i], cells[j])
            if newval >= 0.0 and ijAdjacent:
                noisyCounts[i][j] = float(newval)
            else:
                noisyCounts[i][j] = 0.0

    noisyProbs = [[0.0 for _ in range(n)] for _ in range(n)]
    for i in range(n):
        sumOfRow = sum(noisyCounts[i])
        if sumOfRow == 0.0:
            for j in range(n):
                noisyProbs[i][j] = 0.0
        else:
            for j in range(n):
                noisyProbs[i][j] = noisyCounts[i][j] / sumOfRow

    return noisyProbs


def precomputeMarkov(oneStepMatrix: List[List[float]], maxSteps: int) -> List[List[List[float]]]:
    """
    对应 Main.precomputeMarkov()
    注意：源码里 0-step 位置放的也是 oneStepMatrix，占位用。
    """
    tbR: List[List[List[float]]] = []
    tbR.append(oneStepMatrix)  # placeholder
    tbR.append(oneStepMatrix)  # 1-step
    for i in range(2, maxSteps + 1):
        prevStepMatrix = tbR[i - 1]
        currStepMatrix = matrix_multiply(prevStepMatrix, oneStepMatrix)
        tbR.append(currStepMatrix)
    return tbR


def findWithMarkov(
    prevCell: Cell,
    eventualCell: Cell,
    step1matrix: List[List[float]],
    stepNmatrix: List[List[float]],
    g: Grid,
    rng,
) -> Cell:
    """
    对应 Main.findWithMarkov()
    """
    candidateCells = g.getAdjacentCells(prevCell)
    candidateProbs: List[float] = []

    for thisCandidate in candidateCells:
        rowNo = g.getPosInListForm(prevCell)
        colNo = g.getPosInListForm(thisCandidate)
        prob1 = step1matrix[rowNo][colNo]

        rowNo = g.getPosInListForm(thisCandidate)
        colNo = g.getPosInListForm(eventualCell)
        prob2 = stepNmatrix[rowNo][colNo]

        candidateProbs.append(prob1 * prob2)

    s = sum(candidateProbs)
    if s < 1e-5:
        directRoute = g.giveInterpolatedRoute(prevCell, eventualCell)
        if len(directRoute) > 1:
            return directRoute[1]
        return eventualCell

    normalized = [p / s for p in candidateProbs]
    idx = rng.categorical(normalized)
    return candidateCells[idx]