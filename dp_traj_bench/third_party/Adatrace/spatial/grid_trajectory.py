from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from ..geometry.point import Point
from ..geometry.trajectory import Trajectory
from .cell import Cell
from .grid import Grid


@dataclass
class GridTrajectory:
    trajCells: List[Cell]

    @classmethod
    def fromTrajectory(
        cls,
        t: Trajectory,
        g: Grid,
        interpWanted: bool,
        removeDuplicates: bool = True,
        strictBoundaryFix: bool = True,
        strictSingletonFix: bool = True,
    ) -> "GridTrajectory":
        trajCells: List[Cell] = []

        for i in range(t.getSize()):
            p = t.getPoint(i)
            matched: Optional[Cell] = None

            for c in g.getCells():
                if c.inCell(p):
                    matched = c
                    break

            if matched is None and strictBoundaryFix:
                p2 = Point(p.getX() - 0.001, p.getY() - 0.001)
                for c in g.getCells():
                    if c.inCell(p2):
                        matched = c
                        break

            if matched is None:
                matched = g.getCellMatrix()[0][0]

            trajCells.append(matched)

        processed = trajCells

        if removeDuplicates and len(processed) >= 1:
            newTrajCells: List[Cell] = [processed[0]]

            for i in range(1, len(processed) - 1):
                prevCell = newTrajCells[-1]
                currCell = processed[i]
                if prevCell is currCell:
                    continue
                newTrajCells.append(currCell)

            if processed[-1] is not newTrajCells[-1]:
                newTrajCells.append(processed[-1])

            if strictSingletonFix and len(newTrajCells) == 1:
                newTrajCells.append(processed[-1])

            processed = newTrajCells

        if interpWanted and len(processed) >= 2:
            interpolated: List[Cell] = []
            for i in range(len(processed) - 1):
                curr = processed[i]
                nxt = processed[i + 1]
                if curr is nxt or g.areAdjacent(curr, nxt):
                    interpolated.append(curr)
                else:
                    interpolated.extend(g.giveInterpolatedRoute(curr, nxt))
            interpolated.append(processed[-1])
            processed = interpolated

        return cls(processed)

    def getCells(self) -> List[Cell]:
        return self.trajCells

    def __str__(self) -> str:
        return "[" + ",".join(c.getName() for c in self.trajCells) + "]"