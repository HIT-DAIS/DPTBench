from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass
class Point:
    """
    Java 对应：
    xCoord -> longitude
    yCoord -> latitude
    """
    x: float
    y: float

    def getX(self) -> float:
        return self.x

    def getY(self) -> float:
        return self.y

    def euclideanDistTo(self, other: "Point") -> float:
        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx * dx + dy * dy)

    def isEqualTo(self, other: "Point") -> bool:
        return self.x == other.x and self.y == other.y

    def __str__(self) -> str:
        return f"({self.x},{self.y})"