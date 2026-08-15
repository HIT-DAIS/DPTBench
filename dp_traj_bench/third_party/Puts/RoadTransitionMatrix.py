# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/4 12:09 下午
"""
from GlobalDatabase import GlobalDatabase, CpathDatabase
import numpy as np
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

# 为了压缩Markov矩阵的大小，我们对生成过程中使用的路段以字典进行了编码/解码。
# 因此，在输出路段序列时，需要将路段解码成路网上对应的道路。


class RoadTransitionMatrix:
    def __init__(self, globalDB: GlobalDatabase, privBudget=-1):
        self.usedRoad = globalDB.getCpathDatabase().getusedRoad()
        self.adjacentNextRoad = globalDB.getRoadGeometry().getAdjacentRoad()
        self.unAdjaceRoadTransitionMatrix = self.buildunAdjaceRoadTransitionMatrix()
        self.noisyRoadTransitionProbsMatrix = self.buildRoadTransitionProbsMatrix(globalDB.getCpathDatabase(), privBudget)

    def buildunAdjaceRoadTransitionMatrix(self):
        # 生成一个基于路网的转移可能矩阵，该矩阵中为0的地方，表示不可能发生转移。
        unAdjaceRoadTransitionMatrix = np.zeros((len(self.usedRoad), len(self.usedRoad)))
        for i in range(len(self.usedRoad)):
            adjroad = [j for j in self.adjacentNextRoad[i]]
            unAdjaceRoadTransitionMatrix[i][adjroad] = 1
        return unAdjaceRoadTransitionMatrix

    def buildRoadTransitionProbsMatrix(self, cpathDb: CpathDatabase, privacyBudget):
        # init Markov Probs
        matrixCount = np.zeros(shape=(len(self.usedRoad), len(self.usedRoad)))
        # fill transition count
        roadSequence_List = cpathDb.getTrajs()
        for roadSequence in roadSequence_List:
            for i in range(len(roadSequence) - 1):
                currRoad = roadSequence[i]
                nextRoad = roadSequence[i + 1]
                matrixCount[int(currRoad)][int(nextRoad)] += 1 / (len(roadSequence) - 1)

        # Add noise to Obtain noisyCounts
        if privacyBudget > 0:
            noise = np.random.laplace(loc=0,
                                      scale=1 / privacyBudget,
                                      size=matrixCount.shape)
            # print(noise)
            # matrixProb[matrixProb > 0] = matrixProb[matrixProb > 0] + noise
            matrixCount = matrixCount + noise
            # post-precessing: 1. 路段只能向相邻路段转移;  概率小于0则值为零；
            # 1.
            matrixCount[self.unAdjaceRoadTransitionMatrix == 0] = 0
            # 2.
            matrixCount[matrixCount < 0] = 0

        noisyRoadTransitionProbsMatrix = np.divide(matrixCount, matrixCount.sum(axis=1, keepdims=True), where=matrixCount.sum(axis=1, keepdims=True) != 0)
        _LOGGER.info("Obtain Noisy Transition Probs Matrix")
        return noisyRoadTransitionProbsMatrix

    def getnoisyRoadTransitionProbsMatrix(self):
        return self.noisyRoadTransitionProbsMatrix

    def getunAdjaceRoadTransitionMatrix(self):
        return self.unAdjaceRoadTransitionMatrix
