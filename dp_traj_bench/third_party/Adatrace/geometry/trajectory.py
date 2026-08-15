from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .point import Point


@dataclass
class Trajectory:
    points: List[Point] = field(default_factory=list)

    def addCoordinates(self, x: float, y: float) -> None:
        self.points.append(Point(x, y))

    def addPoint(self, p: Point) -> None:
        self.points.append(p)

    def getSize(self) -> int:
        return len(self.points)

    def getPoint(self, pos: int) -> Point:
        return self.points[pos]

    def getMinXCoord(self) -> float:
        return min(p.x for p in self.points)

    def getMaxXCoord(self) -> float:
        return max(p.x for p in self.points)

    def getMinYCoord(self) -> float:
        return min(p.y for p in self.points)

    def getMaxYCoord(self) -> float:
        return max(p.y for p in self.points)

    def getDiameter(self) -> float:
        diameter = 0.0
        for i in range(len(self.points)):
            for j in range(i + 1, len(self.points)):
                curr = self.points[i].euclideanDistTo(self.points[j])
                if curr > diameter:
                    diameter = curr
        return diameter

    def getDistanceTravelled(self) -> float:
        total = 0.0
        for i in range(len(self.points) - 1):
            total += self.points[i].euclideanDistTo(self.points[i + 1])
        return total

    def getSniffedPoints(self, sniffZone) -> List[Point]:
        """
        返回第一次进入 sniffZone 后的连续停留片段。
        """
        tbr: List[Point] = []
        sniffing = False
        for p in self.points:
            inside = sniffZone.inCell(p)
            if inside and not sniffing:
                sniffing = True
                tbr.append(p)
            elif inside and sniffing:
                tbr.append(p)
            elif (not inside) and sniffing:
                return tbr
        return tbr

    def calcIntersectionWith(self, t2: "Trajectory", tol: float = 1e-3) -> List[Point]:
        intersecting: List[Point] = []
        for p in self.points:
            for cand in t2.points:
                if p.euclideanDistTo(cand) < tol:
                    intersecting.append(p)
                    break
        return intersecting

    def calcIntersectionCount(self, t2: "Trajectory", tol: float = 1e-3) -> int:
        return len(self.calcIntersectionWith(t2, tol=tol))

    def calculateDTWto(self, t2: "Trajectory") -> float:
        from Adatrace.evaluation.evaluation import calculateDTW
        return calculateDTW(self.points, t2.points)

    def __str__(self) -> str:
        return "[" + ",".join(str(p) for p in self.points) + "]"