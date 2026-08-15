# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 9:32 下午
"""
import logging
from Grid import Grid
from Cell import Cell
# from shapely.geometry import Point

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class GridTrajectory:
    def __init__(self, t: list, g: Grid, interpWanted: bool):
        # t is a list of gps coords
        self.trajCells = []
        # convert trajectory t to a gridtrajectory using grid g
        gridCells = g.getCells()
        for p in t:
            # found = False
            for c in gridCells:
                if c.inCell(p):
                    self.trajCells.append(c)
                    # found = True
                    break
            # if not found:
            #     # 卡在边上了
            #     _LOGGER.info("error: no find cell")
            #     exit(1)

        # removal of duplicates phase
        newTrajCells = []
        newTrajCells.append(self.trajCells[0])
        for i in range(len(self.trajCells)-1)[1:]:
            if self.trajCells[i].equals(newTrajCells[-1]):
                pass
            else:
                newTrajCells.append(self.trajCells[i])


        # to fix trip distribution
        if len(newTrajCells) == 1:
            newTrajCells.append(self.trajCells[-1])

        # END - interpolate trajectory cells if wanted&required
        self.trajCells = newTrajCells

        if interpWanted:
            finTrajCells = []
            for i in range(len(self.trajCells) - 1):
                current = self.trajCells[i]
                next = self.trajCells[i + 1]
                # if current == next or g.areAdjacent(current, next):
                if current == next or g.areAdjacent(current, next):
                    finTrajCells.append(current)
                else:
                    for c in g.giveInterpolatedRoute(current, next):
                        finTrajCells.append(c)
            finTrajCells.append(self.trajCells[-1])
            self.trajCells = finTrajCells

    def getCells(self):
        return self.trajCells

    def passesThrough(self, c: Cell):
        for tc in self.trajCells:
            # if c == tc:
            if c.equals(tc):
                return True
        return False

    def getSize(self):
        return len(self.trajCells)