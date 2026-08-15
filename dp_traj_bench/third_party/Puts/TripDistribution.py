# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 9:48 下午
"""
from Grid import Grid
import numpy as np
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class TripDistribution:
    def __init__(self, trajs: list, g: Grid):
        # trajs is a list of traj which is a list of coords
        self.cellList = g.getCells()
        self.tripProbabilities = np.zeros((len(self.cellList), len(self.cellList)))
        tripCounts = np.zeros((len(self.cellList), len(self.cellList)))
        for traj in trajs:
            startCell = traj.getCells()[0]
            endCell = traj.getCells()[-1]
            startpos = -1
            endpos = -1
            startfound = False
            endfound = False
            for i in range(len(self.cellList)):
                # if self.cellList[i].isEquals(startCell):
                if self.cellList[i].getName() == startCell.getName():
                    startpos = i
                    startfound = True
                # if self.cellList[i].isEquals(endCell):
                if self.cellList[i].getName() == endCell.getName():
                    endpos = i
                    endfound = True
                if startfound and endfound:
                    break

            if startfound == False or endfound == False:
                _LOGGER.info(
                    "Unknown cell in a trajectory, couldnt build trip distr.")
                exit(1)

            tripCounts[startpos][endpos] += 1

        # convert from tripCounts to tripProbabilities
        sum = np.sum(tripCounts)
        self.tripProbabilities = tripCounts / sum

    def getTripProbabilities(self):
        return self.tripProbabilities

    def getTripProbsAsList(self):
        tbr = []
        x = self.tripProbabilities.shape[0]
        y = self.tripProbabilities.shape[1]
        for i in range(x):
            for j in range(y):
                tbr.append(self.tripProbabilities[i][j])
        return tbr