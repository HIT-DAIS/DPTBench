# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/5 1:55 下午
"""
from GlobalDatabase import GlobalDatabase, MatchedGPSDatabase, OpathDatabase, CpathDatabase, RoadGeometry
import logging
import numpy as np
import matplotlib.pyplot as plt
import math
import random
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class RoadSpeedSample():
    def __init__(
            self,
            globalDB: GlobalDatabase,
            classiferNum: int,
            minspeed,
            maxspeed,
            privBudget=-1):
        self.minSpeed = minspeed
        self.maxSpeed = maxspeed
        # key:int value:list->int float
        self.roadAveSpeedDic = self.buildroadAveSpeedDic(globalDB)

        # key: int value:dic->str(speed range):count(int)
        self.roadNoisySpeedClassiferDic = self.buildNoisyRoadAveSpeedClassiferCountDic(
            classiferNum, minspeed, maxspeed, privBudget)
        # key: int value:dic->str(speed range):count(int)
        self.roadNoiseSpeedProbsClassiferDic = self.buildNoisyRoadAveSpeedClassiferProbsDic()
        # float
    def buildroadAveSpeedDic(self,globalDB: GlobalDatabase):
        roadAveSpeedDic = {}
        # parameters
        usedroad = globalDB.getCpathDatabase().getusedRoad()
        gpsTrajList = globalDB.getMatchedGPSDatabase().getTrajs()
        opathList = globalDB.getOpathDatabase().getTrajs()
        cpathList = globalDB.getCpathDatabase().getTrajs()

        for i in range(len(usedroad)):
            roadAveSpeedDic[i] = []

        # record the average speed of different roads
        for gpsTraj, opath in zip(gpsTrajList, opathList):
            # record same road id
            indexList = {}
            for i, road in enumerate(opath):
                if road not in indexList.keys():
                    indexList[road]=[]
                indexList[road].append(i)
            # road id : index1,index2,....
            for road, indexs in indexList.items():
                if len(indexs)>1:
                    distance = 0
                    pointcount = 0
                    for j in range(len(indexs)-1):
                        # 如果索引是连续的，则可以用于计算速度
                        if indexs[j+1]-indexs[j]==1:
                            p_1 = gpsTraj[indexs[j]]
                            p_2 = gpsTraj[indexs[j+1]]
                            distance += self.eucDistance(p_1[0],p_1[1],p_2[0],p_2[1])
                            pointcount += 1
                    if pointcount > 0:
                        aveSpeed = distance/pointcount
                        if aveSpeed < self.maxSpeed:
                            roadAveSpeedDic[int(road)].append(aveSpeed)

        # global average speed
        sumSpeed  = 0
        count = 0
        AveSpeedList = []
        for speeds in roadAveSpeedDic.values():
            if len(speeds) > 0:
                for speed in speeds:
                    AveSpeedList.append(speed)
        sumSpeed += sum(AveSpeedList)
        count += len(AveSpeedList)
        self.globalAveSpeed = sumSpeed/count
        # self.plotAveSpeedDis(roadAveSpeedDic)
        for road in roadAveSpeedDic.keys():
            if len(roadAveSpeedDic[road]) == 0:
                roadAveSpeedDic[road].append(self.globalAveSpeed)
        return roadAveSpeedDic

    def buildNoisyRoadAveSpeedClassiferCountDic(self, classiferNum, minspeed, maxspeed, privBudget):
        roadSpeedClassiferDic = {}
        minSpeed = minspeed
        maxSpeed = maxspeed
        # for road, speeds in self.roadAveSpeedDic.items():
        #     if maxSpeed < max(speeds):
        #         maxSpeed = max(speeds)
        inter = (maxSpeed - minSpeed) / classiferNum

        for road, speeds in self.roadAveSpeedDic.items():
            speedClassiferDic = {}
            for i in range(classiferNum):
                bottom_speed = minSpeed + i * inter
                top_speed = minSpeed + (i + 1) * inter
                classifer = (bottom_speed,top_speed)
                count = 0
                for speed in speeds:
                    if speed >= bottom_speed and speed < top_speed:
                        count +=1
                    elif speed == maxSpeed:
                        count +=1
                speedClassiferDic[classifer]= count
            roadSpeedClassiferDic[road] = speedClassiferDic

        # add noise
        if privBudget > 0:
            # key: int value:dic->str(speed range):count(int)
            for road in roadSpeedClassiferDic.values():
                for key, value in road.items():
                    noiseCount = value + np.random.laplace(loc=0, scale=1 / privBudget)
                    noiseCount = round(noiseCount)
                    if noiseCount <= 0:
                        noiseCount = 0
                    road[key] = noiseCount
        _LOGGER.info(
            "The privacy budget of Speed Distribution : {}".format(privBudget))
        return roadSpeedClassiferDic

    def plotAveSpeedDis(self, roadAveSpeedDic):
        aveSpeedList = []
        for speeds in roadAveSpeedDic.values():
            if len(speeds)>0:
                for speed in speeds:
                    aveSpeedList.append(speed)
        maxsp = 0.000375*3
        minsp = 0
        inter = (maxsp-minsp)/20
        SpeedClassiferDic = {}
        for i in range(20):
            bottom = inter*i+minsp
            top = inter*(i+1)+minsp
            count = 0
            for speed in aveSpeedList:
                if speed>=bottom and speed<top:
                    count+=1
                elif speed == maxsp:
                    count+=1
            index = "{}:{}".format(bottom,top)
            SpeedClassiferDic[index]=count
        plt.figure(figsize=(16,9), dpi=80)
        xx = [key for key in SpeedClassiferDic.keys()]
        yy = [value for value in SpeedClassiferDic.values() ]
        plt.hist(xx,15)
        plt.show()

    def buildNoisyRoadAveSpeedClassiferProbsDic(self):
        roadNoisySpeedClassiferProbsDic = {}
        for road, speedDic in self.roadNoisySpeedClassiferDic.items():
            speedProbsDis = {}
            # 总计数
            sum = 0
            # 大于0的分类数目
            count = 0
            for key, value in speedDic.items():
                sum += value
                count += 1
            for key, value in speedDic.items():
                if sum == 0 :
                    speedProbsDis[key] = 0
                else:
                    speedProbsDis[key] = value / sum
            roadNoisySpeedClassiferProbsDic[road] = speedProbsDis
        return roadNoisySpeedClassiferProbsDic

    def sampleRoadSpeed(self, index):
        roadNoisySpeedProbsDis = self.roadNoiseSpeedProbsClassiferDic[index]
        randomVal = np.random.random()
        totalSoFar = 0
        for key, value in roadNoisySpeedProbsDis.items():
            totalSoFar += value
            if totalSoFar >= randomVal:
                min_speed = key[0]
                max_speed = key[1]
                speed = random.uniform(float(min_speed), float(max_speed))
                # speed = (float(min_speed)+float(max_speed))/2
                return speed

        # 如果由于噪声导致所有的计数为0，则返回平均速度
        return self.globalAveSpeed

    def getAverageSpeed(self):
        return self.globalAveSpeed

    def eucDistance (self, p1x, p1y, p2x, p2y):
        return math.sqrt((p2x-p1x)*(p2x-p1x) + (p2y-p1y)*(p2y-p1y))