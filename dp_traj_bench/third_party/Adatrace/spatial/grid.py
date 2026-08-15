from __future__ import annotations

from typing import List, Tuple

from .cell import Cell


class Grid:
    def __init__(self, cellCount: int, minX: float, maxX: float, minY: float, maxY: float):
        self.cellCount = cellCount
        self.minX = minX
        self.maxX = maxX
        self.minY = minY
        self.maxY = maxY

        self.cells: List[Cell] = []
        self.cellMatrix: List[List[Cell]] = [[None for _ in range(cellCount)] for _ in range(cellCount)]  # type: ignore

        xIncrement = (maxX - minX) / cellCount
        yIncrement = (maxY - minY) / cellCount

        for i in range(cellCount):
            currx = minX + i * xIncrement
            for j in range(cellCount):
                curry = minY + j * yIncrement
                c = Cell(currx, curry, xIncrement, yIncrement, f"{i},{j}")
                self.cells.append(c)
                self.cellMatrix[i][j] = c

    def getCells(self) -> List[Cell]:
        return self.cells

    def getCellMatrix(self) -> List[List[Cell]]:
        return self.cellMatrix

    def getPosInListForm(self, c: Cell) -> int:
        return self.cells.index(c)

    @staticmethod
    def _coords_from_name(c: Cell) -> Tuple[int, int]:
        xstr, ystr = c.getName().split(",")
        return int(xstr), int(ystr)

    def areAdjacent(self, c1: Cell, c2: Cell) -> bool:
        x1, y1 = self._coords_from_name(c1)
        x2, y2 = self._coords_from_name(c2)
        return (
            (x1 == x2 + 1 and y1 == y2) or
            (x1 == x2 - 1 and y1 == y2) or
            (x1 == x2 and y1 == y2 + 1) or
            (x1 == x2 and y1 == y2 - 1) or
            (x1 == x2 + 1 and y1 == y2 + 1) or
            (x1 == x2 - 1 and y1 == y2 - 1) or
            (x1 == x2 + 1 and y1 == y2 - 1) or
            (x1 == x2 - 1 and y1 == y2 + 1)
        )

    def getAdjacentCells(self, c: Cell) -> List[Cell]:
        return [cand for cand in self.cells if self.areAdjacent(c, cand)]

    def giveInterpolatedRoute(self, start: Cell, end: Cell) -> List[Cell]:
        currx, curry = self._coords_from_name(start)
        endx, endy = self._coords_from_name(end)

        route: List[Cell] = []
        while currx != endx or curry != endy:
            route.append(self.cellMatrix[currx][curry])

            if currx < endx:
                currx += 1
            elif currx > endx:
                currx -= 1

            if curry < endy:
                curry += 1
            elif curry > endy:
                curry -= 1

        return route

    def findShortestLengthBetween(self, start: Cell, end: Cell) -> int:
        route = self.giveInterpolatedRoute(start, end)
        route.append(end)
        return len(route)