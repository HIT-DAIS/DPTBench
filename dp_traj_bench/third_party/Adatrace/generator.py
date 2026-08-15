from __future__ import annotations

from typing import List

from .config import AdaTraceConfig
from .geometry.trajectory import Trajectory
from .io_utils import (
    get_data_boundaries,
    convert_traj_to_grid_traj,
    convert_grid_traj_to_traj,
)
from .models.length_distribution import LengthDistribution
from .models.markov import (
    extractMarkovProbs,
    findWithMarkov,
    getMarkovList,
    precomputeMarkov,
)
from .models.trip_distribution import TripDistribution
from .spatial.cell import Cell
from .spatial.grid import Grid
from .spatial.grid_trajectory import GridTrajectory
from .utils.random_utils import RNG


class AdaTraceGenerator:
    def __init__(self, config: AdaTraceConfig):
        self.config = config
        self.rng = RNG(config.seed)

    def convertTrajToGridTrajAdaptive(
        self,
        origDB: List[Trajectory],
        g: Grid,
        interp: bool,
        epsilon: float,
        unusedEpsilon: float,
    ) -> List[GridTrajectory]:
        compat = self.config.compat
        tbr = convert_traj_to_grid_traj(
            origDB,
            g,
            interp,
            removeDuplicates=True,
            strictBoundaryFix=compat.strict_boundary_fallback,
            strictSingletonFix=compat.strict_singleton_fix,
        )

        cellDensities = {c: 0.0 for c in g.getCells()}
        for t in tbr:
            cells = t.getCells()
            if len(cells) == 0:
                continue
            for c in cells:
                cellDensities[c] += 1.0 / len(cells)

        import numpy as np
        np_rng = np.random.default_rng(self.config.seed)
        scale = 1.0 / epsilon if epsilon > 0 else 1e12

        for c in g.getCells():
            noisy = cellDensities[c] + np_rng.laplace(0.0, scale)
            if noisy < 0.0001:
                noisy = 0.0
            cellDensities[c] = noisy

        for c in g.getCells():
            c.divideFurther(
                cellDensities[c],
                epsilon + unusedEpsilon,
                origDB,
                strict=self.config.compat.strict_cell_division,
            )

        return tbr

    def generateSyntheticTrajs(
        self,
        g: Grid,
        td: TripDistribution,
        ld: LengthDistribution,
        markovProbs: List[List[float]],
        desiredTrajCount: int,
    ) -> List[GridTrajectory]:
        tbr: List[GridTrajectory] = []
        transitionMatrices = precomputeMarkov(markovProbs, 100)

        for _ in range(desiredTrajCount):
            c = td.sampleStartEndCells(self.rng)
            startCell = c[0]
            endCell = c[1]

            minLen = g.findShortestLengthBetween(startCell, endCell)
            extraLen = ld.getLengthSample(startCell, endCell, self.rng)
            totalLen = minLen + extraLen

            newTrajCells: List[Cell] = [startCell for _ in range(totalLen)]
            newTrajCells[0] = startCell
            newTrajCells[totalLen - 1] = endCell

            for i in range(1, totalLen - 1):
                prevCell = newTrajCells[i - 1]
                eventualCell = newTrajCells[-1]
                stepsToEventual = totalLen - i - 1
                step1matrix = transitionMatrices[1]
                stepNmatrix = transitionMatrices[stepsToEventual]
                newTrajCells[i] = findWithMarkov(
                    prevCell,
                    eventualCell,
                    step1matrix,
                    stepNmatrix,
                    g,
                    self.rng,
                )

            tbr.append(GridTrajectory(newTrajCells))

        return tbr

    def Synthesize_Trajectories(
        self,
        originalDatabase: List[Trajectory],
    ) -> List[Trajectory]:
        compat = self.config.compat
        interp = self.config.interp
        cellCount = self.config.cell_count
        w_grid, w_markov, w_trip, w_length = self.config.budget_weights
        totalEpsilon = self.config.total_epsilon

        boundaries = get_data_boundaries(originalDatabase)
        minX, maxX, minY, maxY = boundaries

        grid = Grid(cellCount, minX, maxX, minY, maxY)

        print("Adaptive grid....", end="")
        origDBgrid = self.convertTrajToGridTrajAdaptive(
            originalDatabase,
            grid,
            interp,
            w_grid * totalEpsilon,
            (1.0 - w_grid) * totalEpsilon,
        )
        print("OK!")

        print("Markov mobility model....", end="")
        markovTransitionProbs = extractMarkovProbs(
            origDBgrid,
            grid,
            w_markov * totalEpsilon,
            seed=self.config.seed,
        )
        print("OK!")

        print("Trip distribution....", end="")
        td = TripDistribution(
            origDBgrid,
            grid,
            w_trip * totalEpsilon,
            seed=self.config.seed,
            strictTripZeroSum=compat.strict_trip_zero_sum,
        )
        print("OK!")

        print("Length distribution....", end="")
        ld = LengthDistribution(
            origDBgrid,
            grid,
            w_length * totalEpsilon,
            seed=self.config.seed,
        )
        print("OK!")

        print("Generating synthetic trajectory database...")
        synDBgrid = self.generateSyntheticTrajs(
            grid,
            td,
            ld,
            markovTransitionProbs,
            len(origDBgrid),
        )

        if self.config.attacks_on:
            raise NotImplementedError("attacks_on=True will be added after the base generator is verified.")

        syntheticDB = convert_grid_traj_to_traj(
            synDBgrid,
            grid,
            rng=self.rng,
            strictCellSampling=compat.strict_cell_sampling,
        )
        return syntheticDB

    def fit_generate(self, originalDatabase: List[Trajectory]) -> List[Trajectory]:
        return self.Synthesize_Trajectories(originalDatabase)