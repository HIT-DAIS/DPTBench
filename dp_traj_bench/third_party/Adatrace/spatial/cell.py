from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional
import math

from ..geometry.point import Point
from ..geometry.trajectory import Trajectory
from ..utils.random_utils import RNG


@dataclass(eq=False)
class Cell:
    minX: float
    minY: float
    xIncrement: float
    yIncrement: float
    name: str
    level2cells: List["Cell"] = field(default_factory=list)
    level2densities: List[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.maxX = self.minX + self.xIncrement
        self.maxY = self.minY + self.yIncrement

    def getName(self) -> str:
        return self.name

    def inCell(self, p: Point) -> bool:
        return (self.minX <= p.x <= self.maxX) and (self.minY <= p.y <= self.maxY)

    def divideFurther(
        self,
        noisyDensity: float,
        epsLeft: float,
        db: List[Trajectory],
        strict: bool = True,
    ) -> None:
        if epsLeft <= 0:
            lvl2cell = 1
        else:
            lvl2cell = int(math.ceil((5.0 * noisyDensity) / (len(db) * epsLeft)))

        if strict:
            if lvl2cell < 0:
                lvl2cell = 1
        else:
            if lvl2cell < 1:
                lvl2cell = 1

        # 即使 strict=True，也避免 0 造成除零
        if lvl2cell == 0:
            lvl2cell = 1

        xInc = (self.maxX - self.minX) / lvl2cell
        yInc = (self.maxY - self.minY) / lvl2cell

        self.level2cells = []
        self.level2densities = []

        for i in range(lvl2cell):
            currx = self.minX + i * xInc
            for j in range(lvl2cell):
                curry = self.minY + j * yInc
                newName = f"{self.name}->{i},{j}"
                self.level2cells.append(Cell(currx, curry, xInc, yInc, newName))

        densities: List[float] = []
        totaldensity = 0.0

        for subcell in self.level2cells:
            lvl2cellDensity = 0.0
            for t in db:
                for k in range(t.getSize()):
                    if subcell.inCell(t.getPoint(k)):
                        lvl2cellDensity += 1.0
                        break
            densities.append(lvl2cellDensity)
            totaldensity += lvl2cellDensity

        if totaldensity <= 0:
            uniform = 1.0 / len(self.level2cells) if self.level2cells else 1.0
            self.level2densities = [uniform for _ in self.level2cells]
        else:
            self.level2densities = [d / totaldensity for d in densities]

    def sampleRandomPoint(
        self,
        rng: Optional[RNG] = None,
        strict: bool = True,
    ) -> Point:
        rng = rng or RNG()

        if len(self.level2cells) <= 1:
            xcoord = self.minX + rng.random() * (self.maxX - self.minX)
            ycoord = self.minY + rng.random() * (self.maxY - self.minY)
            return Point(xcoord, ycoord)

        randVal = rng.random()
        seen = 0.0
        chosen = self.level2cells[-1]
        for c, prob in zip(self.level2cells, self.level2densities):
            seen += prob
            if seen >= randVal:
                chosen = c
                break

        if strict:
            # 严格对齐源码：这里故意使用父 cell 的宽高
            xcoord = chosen.minX + rng.random() * (self.maxX - self.minX)
            ycoord = chosen.minY + rng.random() * (self.maxY - self.minY)
        else:
            # 修正版：在子 cell 内部采样
            xcoord = chosen.minX + rng.random() * (chosen.maxX - chosen.minX)
            ycoord = chosen.minY + rng.random() * (chosen.maxY - chosen.minY)

        return Point(xcoord, ycoord)

    def __str__(self) -> str:
        return self.name

    def __hash__(self) -> int:
        return hash(self.name)