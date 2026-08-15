# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/4 10:02 上午
"""
from GlobalDatabase import GlobalDatabase, CpathDatabase
from shapely.geometry import LineString
import numpy as np
import logging
import random
from RegionMap import RegionMap
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

# Q1：Start and End Road Pair Distribution
# Sample a src-dest road pair from distribution
class SrcDestRegionsSample:
    def __init__(self, globalDB: GlobalDatabase, privBudget=-1):
        # str to int
        self.regionMap = globalDB.getRegionMap()
        self.noisyRegionsProbabilitiesMartrix =  self.buildNoisySrcDestRegionsCount(globalDB, privBudget)
        # self.noisyProbabilitiesMartrix = self.buildNoisyTripCount(globalDB, privBudget)

    def buildNoisySrcDestRegionsCount(self, globalDB: GlobalDatabase, privBudget=-1):
        SrcDestCountMartix = np.zeros(shape=(self.regionMap.getNumber(), self.regionMap.getNumber()))

        # 讨论：
        # 起止区域查询：以起止轨迹点为准 or 以起止路段为准
        TrajsList = globalDB.cpathDB.getTrajs()
        for Traj in TrajsList:
            srcRegionIndex = self.regionMap.findRegion(Traj[0])
            destRegionIndex = self.regionMap.findRegion(Traj[-1])
            SrcDestCountMartix[srcRegionIndex][destRegionIndex] = SrcDestCountMartix[srcRegionIndex][destRegionIndex] + 1

        # add noise
        if privBudget > 0:
            # loc: \mu, scale: \lambda, size:
            noise = np.random.laplace(loc=0,
                                      scale=1 / privBudget,
                                      size=SrcDestCountMartix.shape)
            SrcDestCountMartix = SrcDestCountMartix + noise

            # post-process :
            # if count less 0, set count equal 0
            SrcDestCountMartix[SrcDestCountMartix < 0] = 0
            # round count (int)
            SrcDestCountMartix = np.round(SrcDestCountMartix)

            # convert from tripCounts to tripProbabilities
        totalCount = np.sum(SrcDestCountMartix)
        SrcDestProbsMartix = SrcDestCountMartix / totalCount

        _LOGGER.info(
            "The privacy budget of the trip distribution is {}".format(privBudget))
        return SrcDestProbsMartix

    def sample(self):
        randomVal = np.random.random()
        totalSoFar = 0
        for i in range(self.regionMap.getNumber()):
            for j in range(self.regionMap.getNumber()):
                totalSoFar += self.noisyRegionsProbabilitiesMartrix[i][j]
                if totalSoFar >= randomVal:
                    src = self.regionMap.getRegion(i).sampleRoad()
                    dest = self.regionMap.getRegion(j).sampleRoad()
                    if src == None or dest == None:
                        print("t")
                    return src, dest
                    # TEST
                    # return self.regionMap.getRegion(i).sampleSrcRoad(), self.regionMap.getRegion(j).sampledestRoad()
        _LOGGER.info("Error: Failed to sample Src and Dest Road")
        return None


    # def buildNoisyTripCount(self, globalDB: GlobalDatabase, privBudget=-1):
    #     SrcDestCountMartix = np.zeros(shape=(len(self.usedRoad), len(self.usedRoad)))
    #     # count src-dest road pair
    #     roadSequence_List = globalDB.getCpathDatabase().getTrajs()
    #     for i, roadSequence in enumerate(roadSequence_List):
    #         srcRoad = roadSequence[0]
    #         destRoad = roadSequence[-1]
    #         SrcDestCountMartix[int(srcRoad)][int(destRoad)] = SrcDestCountMartix[int(srcRoad)][int(destRoad)] + 1
    #
    #     # add noise
    #     if privBudget > 0:
    #         # loc: \mu, scale: \lambda, size:
    #         # noise = np.random.laplace(loc=0,
    #         #                           scale=1 / privBudget,
    #         #                           size=SrcDestCountMartix.shape)
    #         # SrcDestCountMartix = SrcDestCountMartix + noise
    #
    #         # Test
    #         noise = np.random.laplace(loc=0,
    #                                   scale=1 / privBudget,
    #                                   size=SrcDestCountMartix[SrcDestCountMartix>0].shape)
    #         SrcDestCountMartix[SrcDestCountMartix>0] = SrcDestCountMartix[SrcDestCountMartix>0] + noise
    #
    #
    #         # post-process :
    #         # if count less 0, set count equal 0
    #         SrcDestCountMartix[SrcDestCountMartix < 0] = 0
    #         # round count (int)
    #         SrcDestCountMartix = np.round(SrcDestCountMartix)
    #         # 不允许自己到自己
    #         for i in range(len(self.usedRoad)):
    #             SrcDestCountMartix[i][i]=0
    #
    #     # convert from tripCounts to tripProbabilities
    #     totalCount = np.sum(SrcDestCountMartix)
    #     SrcDestProbsMartix = SrcDestCountMartix / totalCount
    #
    #     _LOGGER.info(
    #         "The privacy budget of the trip distribution is {}".format(privBudget))
    #
    #     self.noisyProbabilitiesList = []
    #     for i in range(len(self.usedRoad)):
    #         self.noisyProbabilitiesList.append(np.sum(SrcDestProbsMartix[i]))
    #
    #     return SrcDestProbsMartix
    #
    # def sample(self):
    #     randomVal = np.random.random()
    #     totalSoFar = 0
    #     for i in range(len(self.usedRoad)):
    #         for j in range(len(self.usedRoad)):
    #             totalSoFar += self.noisyProbabilitiesMartrix[i][j]
    #             if totalSoFar >= randomVal:
    #                 return i, j
    #     _LOGGER.info("Error: Failed to sample Src and Dest Road")
    #     return None
    #
    #
    # def sampleSrcDestRoadPair(self):
    #     randomVal = np.random.random()
    #     totalSoFar = 0
    #     for i in range(len(self.usedRoad)):
    #         if totalSoFar + self.noisyProbabilitiesList[i] < randomVal:
    #             totalSoFar = totalSoFar + self.noisyProbabilitiesList[i]
    #         else:
    #             for j in range(len(self.usedRoad)):
    #                 totalSoFar += self.noisyProbabilitiesMartrix[i][j]
    #                 if totalSoFar >= randomVal:
    #                     return i, j
    #     _LOGGER.info("Error: Failed to sample Src and Dest Road")
    #     return None

