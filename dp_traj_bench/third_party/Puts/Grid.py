# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 9:03 下午
"""
import numpy as np

from Cell import Cell
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

class Grid:
    def __init__(self, cellCount, minX, maxX, minY, maxY):
        self.minX = minX
        self.maxX = maxX
        self.minY = minY
        self.maxY = maxY

        self.topLevelCells = []
        xIncrement = (maxX - minX) / (cellCount)
        yIncrement = (maxY - minY) / (cellCount)
        for i in range(cellCount):
            xLevelcells = []
            for j in range(cellCount):
                xLevelcells.append(Cell(minX + xIncrement * i, minY + yIncrement * j, xIncrement, yIncrement, "{},{}".format(i, j)))
            self.topLevelCells.append(xLevelcells)

        self.cell_list = self.getCells()

    def getN(self):
        return len(self.topLevelCells)

    def getXofCell(self, c1: Cell):
        for i in range(len(self.topLevelCells)):
            for j in range(len(self.topLevelCells)):
                if self.topLevelCells[i][j] == c1:
                    return i+0.0
        return -1

    def getYofCell(self, c1: Cell):
        for i in range(len(self.topLevelCells)):
            for j in range(len(self.topLevelCells)):
                if self.topLevelCells[i][j] == c1:
                    return j+0.0
        return -1

    def getCells(self):
        tbR = []
        for i in range(self.getN()):
            for j in range(self.getN()):
                tbR.append(self.topLevelCells[i][j])
        return tbR

    def getCellMatrix(self):
        return self.topLevelCells

    def areAdjacent(self, c1: Cell, c2: Cell):
        c1x = -1
        c1y = -1
        c2x = -1
        c2y = 1
        c1found = False
        c2found = False

        for i in range(self.getN()):
            for j in range(self.getN()):
                #if c1 == self.topLevelCells[i][j]:
                if c1 == self.topLevelCells[i][j]:
                    c1x = i
                    c1y = j
                    c1found = True
                # if c2 == self.topLevelCells[i][j]:
                if c2 == self.topLevelCells[i][j]:
                    c2x = i
                    c2y = j
                    c2found = True

        if c1found == False or c2found == False:
            return False

        # check adjacency conditions: c1 to c2
        if c2x == c1x + 1 and c2y == c1y:
            return True
        if c2x == c1x + 1 and c2y == c1y + 1:
            return True
        if c2x == c1x and c2y == c1y + 1:
            return True
        if c2x == c1x - 1 and c2y == c1y + 1:
            return True
        if c2x == c1x - 1 and c2y == c1y:
            return True
        if c2x == c1x - 1 and c2y == c1y - 1:
            return True
        if c2x == c1x and c2y == c1y - 1:
            return True
        if c2x == c1x + 1 and c2y == c1y - 1:
            return True
        # check adjacency conditions: c2 to c1 - symmetric to above
        if c1x == c2x + 1 and c1y == c2y:
            return True
        if c1x == c2x + 1 and c1y == c2y + 1:
            return True
        if c1x == c2x and c1y == c2y + 1:
            return True
        if c1x == c2x - 1 and c1y == c2y + 1:
            return True
        if c1x == c2x - 1 and c1y == c2y:
            return True
        if c1x == c2x - 1 and c1y == c2y - 1:
            return True
        if c1x == c2x and c1y == c2y - 1:
            return True
        if c1x == c2x + 1 and c1y == c2y - 1:
            return True
        # no adjacency found?
        return False

    def getAdjacentCells(self, c1: Cell):
        cells = self.getCells()
        tbr = []
        for c in cells:
            if self.areAdjacent(c,c1):
                tbr.append(c)
        return tbr

    # def giveInterpolatedRoute(self, start: Cell, end: Cell):
    #     startx = -1
    #     starty = -1
    #     endx = -1
    #     endy = -1
    #     startfound = False
    #     endfound = False
    #     for i in range(self.getN()):
    #         for j in range(self.getN()):
    #             if start == self.topLevelCells[i][j]:
    #                 startx = i
    #                 starty = j
    #                 startfound = True
    #             if end == self.topLevelCells[i][j]:
    #                 endx = i
    #                 endy = j
    #                 endfound = True
    #     if startfound == False or startfound == False:
    #         _LOGGER.info("cells not found, cannot interpolate")
    #         return None
    #
    #     tbr = []
    #     currx = startx
    #     curry = starty
    #     while True:
    #         tbr.append(self.topLevelCells[currx][curry])
    #         if endx > currx:
    #             currx = currx + 1
    #         elif endx < currx:
    #             currx = currx - 1
    #         else:
    #             currx = currx
    #
    #         if endy > curry:
    #             curry = curry + 1
    #         elif endy < curry:
    #             curry = curry + 1
    #         else:
    #             curry = curry
    #
    #         if currx == endx and curry == endy:
    #             break
    #     return tbr

    def giveInterpolatedRoute(self, start: Cell, end: Cell):
        startx = -1
        starty = -1
        endx = -1
        endy = -1
        startfound = False
        endfound = False

        for i in range(self.getN()):
            for j in range(self.getN()):
                # if start.isEquals(self.topLevelCells[i][j]):
                if start == self.topLevelCells[i][j]:
                    startx = i
                    starty = j
                    startfound = True

                if end == self.topLevelCells[i][j]:
                # if end.isEquals(self.topLevelCells[i][j]):
                    endx = i
                    endy = j
                    endfound = True

        if startfound == False or endfound == False:
            return None

        # compute shortest path between them
        tbr = []
        currx = startx
        curry = starty
        while True:
            # adds startcell, never the endcell
            tbr.append(self.topLevelCells[currx][curry])
            if endx > currx:
                currx = currx + 1
            elif endx < currx:
                currx = currx - 1
            else:
                currx = currx

            if endy > curry:
                curry = curry + 1
            elif endy < curry:
                curry = curry - 1
            else:
                curry = curry

            if currx == endx and curry == endy:
                break

        return tbr

    def findShortestLengthBetween(self, start:Cell, end:Cell):
        shortestPath = self.giveInterpolatedRoute(start, end)
        shortestPath.append(end)
        return len(shortestPath)


    def getunAdjaceCellTransitionMatrix(self):
        unAdjaceCellTransitionMatrix = np.zeros(shape=(len(self.getCells()), len(self.getCells())))

        for i in range(len(self.cell_list)):
            for j in range(len(self.cell_list)):
                if self.areAdjacent(self.cell_list[i], self.cell_list[j]) or i == j:
                    unAdjaceCellTransitionMatrix[i][j] = 1

        return unAdjaceCellTransitionMatrix




