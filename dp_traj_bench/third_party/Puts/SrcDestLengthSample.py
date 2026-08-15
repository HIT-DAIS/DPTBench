# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/4 3:09 下午
"""
from GlobalDatabase import GlobalDatabase
import logging
import math
import numpy as np
from tqdm import trange, tqdm
# from pqdict import PQDict

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class SrcDestLengthSample:
    def __init__(self, globalDB: GlobalDatabase, TransitionMatrixs, safeValue):
        # 索引形式：
        # str to int
        # self.srcDestDurationDic = self.buildDurationDistribution(cpachDb)
        self.usedRoad = globalDB.getCpathDatabase().getusedRoad()
        self.shortestLengthMartrix = globalDB.getRoadGeometry().getshortestLengthMatrix()
        # 得到数据集中存在的trip中对应最大的步长。
        # self.maxLengthMartrix = globalDB.getCpathDatabase().getMaxLengthMatrix()
        # get max Lenngth and set safe value
        self.safeValue = safeValue
        # self.maxLengthMartrix[self.maxLengthMartrix==0] = self.shortestLengthMartrix[self.maxLengthMartrix==0] + 1
        # self.maxLengthMartrix = self.maxLengthMartrix * self.safeValue
        # self.maxLengthMartrix = self.shortestLengthMartrix * self.safeValue

        self.transitionMatrixs = TransitionMatrixs
        # self.srcDestDurationProbsDic = self.buildsrcDestDurationProbsDic(globalDB, TransitionMatrixs)

    def samplesrcDestDurationProbforindex(self,  index):
        srcDestDurationProbsDic = {}
        i,j = index.split(":")
        minLength = int(self.shortestLengthMartrix[int(i)][int(j)])
        # maxLength = int(self.maxLengthMartrix[int(i)][int(j)])
        maxLength = int(minLength * self.safeValue)
        # # 如果数据中不存在这条路段，那么maxLength为0，则将其设置为存在trip的最小步长的safe倍
        # if maxLength == 0:
        #     for n in range(minLength-1, len(self.transitionMatrixs)):
        #         if self.transitionMatrixs[n][int(i)][int(j)] > 0 :
        #             maxLength = n+1
        #             maxLength = int(maxLength * self.safeValue)
        #             break

        if maxLength > len(self.transitionMatrixs):
            maxLength = len(self.transitionMatrixs)


        for k in range(minLength, maxLength):
            srcDestDurationProbsDic[k] = self.transitionMatrixs[k][int(i)][int(j)]
        sumProbs = 0
        for prob in srcDestDurationProbsDic.values():
            sumProbs += prob
        # 如果仍不存在，即这个trip在这个带有噪声的转移矩阵上不存在，因为噪声导致很多路段不能走了。则返回None
        if sumProbs == 0:
            return None

        for length, prob in srcDestDurationProbsDic.items():
            srcDestDurationProbsDic[length] = prob / sumProbs

        randomVal = np.random.random()
        totalSoFar = 0
        for length, prob in srcDestDurationProbsDic.items():
            totalSoFar += prob
            if totalSoFar >= randomVal:
                # 注意，因为length是index，所以真实的长度应该+1
                return length + 1


    def buildsrcDestDurationProbsDic(self, globalDB: GlobalDatabase, TransitionMatrixs:list):
        srcDestDurationDic = {}
        # 初始化
        for i in trange(len(self.usedRoad)):
            for j in range(len(self.usedRoad)):
                index = "{}:{}".format(i,j)
                srcDestDurationDic[index] = {}
                minLength = int(self.shortestLengthMartrix[i][j])
                for k in range(minLength,self.maxLength+1):
                    srcDestDurationDic[index][k] = TransitionMatrixs[k][i][j]

        for index, lengths in srcDestDurationDic.items():
            sumProbs = 0
            for prob in lengths.values():
                sumProbs += prob
            for length, prob in lengths.items():
                lengths[length] = prob/sumProbs
        return srcDestDurationDic

    def samplefromsrcDestLengthDistribution(self, index):
        content = self.srcDestDurationProbsDic[index]
        # 根据概率，返回结果
        randomVal = np.random.random()
        totalSoFar = 0
        for k, v in content.items():
            totalSoFar += v
            if totalSoFar >= randomVal:
                return k
        _LOGGER.info("Error: Failed to sample Src and Dest Road")
        return None

