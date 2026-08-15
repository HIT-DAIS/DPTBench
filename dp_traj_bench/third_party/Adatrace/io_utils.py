from __future__ import annotations

from typing import List

from .geometry.trajectory import Trajectory
from .spatial.grid import Grid
from .spatial.grid_trajectory import GridTrajectory
from .utils.random_utils import RNG


def read_trajectories(path: str) -> List[Trajectory]:
    tbR: List[Trajectory] = []
    trajCount = 0

    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#"):
                trajCount += 1
                continue

            line = line[3:]  # remove leading >0:
            coordPairs = [x for x in line.split(";") if x]

            newTraj = Trajectory()
            for s in coordPairs:
                xstr, ystr = s.split(",")
                newTraj.addCoordinates(float(xstr), float(ystr))
            tbR.append(newTraj)

    print(f"Read {trajCount} trajectories from file.")
    return tbR


def write_trajectories(data: List[Trajectory], filename: str) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        for i, traj in enumerate(data):
            f.write(f"#{i}:\n")
            f.write(">0:")
            for j in range(traj.getSize()):
                p = traj.getPoint(j)
                f.write(f"{p.getX()},{p.getY()};")
            f.write("\n")


def get_data_boundaries(data: List[Trajectory]) -> List[float]:
    dataMinX = min(t.getMinXCoord() for t in data)
    dataMaxX = max(t.getMaxXCoord() for t in data)
    dataMinY = min(t.getMinYCoord() for t in data)
    dataMaxY = max(t.getMaxYCoord() for t in data)
    return [dataMinX, dataMaxX, dataMinY, dataMaxY]


def convert_traj_to_grid_traj(
    origDB: List[Trajectory],
    g: Grid,
    interp: bool,
    removeDuplicates: bool = True,
    strictBoundaryFix: bool = True,
    strictSingletonFix: bool = True,
) -> List[GridTrajectory]:
    return [
        GridTrajectory.fromTrajectory(
            t,
            g,
            interpWanted=interp,
            removeDuplicates=removeDuplicates,
            strictBoundaryFix=strictBoundaryFix,
            strictSingletonFix=strictSingletonFix,
        )
        for t in origDB
    ]


def convert_grid_traj_to_traj(
    inputDB: List[GridTrajectory],
    g: Grid,
    rng: RNG | None = None,
    strictCellSampling: bool = True,
) -> List[Trajectory]:
    rng = rng or RNG()
    tbr: List[Trajectory] = []

    for gt in inputDB:
        out = Trajectory()
        for c in gt.getCells():
            out.addPoint(c.sampleRandomPoint(rng=rng, strict=strictCellSampling))
        tbr.append(out)

    return tbr