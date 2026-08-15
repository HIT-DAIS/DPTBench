# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/12/25 6:53 下午
"""
from shapely.geometry import LineString, Polygon, Point
from tqdm import tqdm
import numpy as np
import logging

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

# 基于路段密度的区域划分地图
## 输入：区域数目 ～ 输出：区域列表
class RegionMap:
    def __init__(self, minX, maxX, minY, maxY, regionCount, roadInformations, CpathDB):
        self.minX = minX
        self.maxX = maxX
        self.minY = minY
        self.maxY = maxY
        self.regionList = self.buildEqualRegionList(minX, maxX, minY, maxY, regionCount, roadInformations, CpathDB)


    def buildEqualRegionList(self,minX, maxX, minY, maxY, regionCount, roadInformations, CpathDB):
        regionList = []

        # num = int(np.sqrt(regionNumber))
        # xIncrement = (maxX - minX) / (num)
        # yIncrement = (maxY - minY) / (num)
        # x_num = int((maxX - minX) / (regionLength))
        # y_num = int((maxY - minY) / (regionLength))
        x_num = regionCount
        y_num = regionCount
        xIncrement = (maxX - minX) / (x_num)
        yIncrement = (maxY - minY) / (y_num)
        for i in range(x_num):
            for j in range(y_num):
                regionList.append(
                    Region(minX + xIncrement * i, minY + yIncrement * j, xIncrement, yIncrement, x_num*i+j))
        # 如果路段的质心位于区域内，则认定该路段属于该区域，并保存
        for i, road in enumerate(roadInformations):
            for region in regionList:
                if region.regionContain(i, road):
                    break

        # 去除不包含路段的区域
        newRegionList = []
        for region in regionList:
            if len(region.areaRoadsList) != 0:
                newRegionList.append(region)

        # 统计超界限的路段
        raw_roadlist = list(range(len(roadInformations)))
        used_roadlist = []
        for region in newRegionList:
            for r in region.areaRoadsList:
                used_roadlist.append(r)
        out_roads = set(raw_roadlist) - set(used_roadlist)

        for i in out_roads:
            for region in regionList:
                if region.regionContainPoint(i, roadInformations[i]):
                    break

        # 根据数据集，统计在每个region中路段出现的频率，并归一化
        for region in newRegionList:
            region.buildRoadProbsDic(CpathDB)

            # TEST
            # region.buildSrcDestRoadProbsDic(CpathDB)

        # DEBUG
        # roadSet = set()
        #
        # for region in regionList:
        #     for road in region.areaRoadsList:
        #         roadSet.add(road)

        return newRegionList

    def findRegion(self, road):
        for index, region in enumerate(self.regionList):
            if region.inRegion(road):
                return index
        _LOGGER.info("can not find ! ")
        exit(0)
        return

    def getNumber(self):
        return len(self.regionList)

    def getRegion(self, index):
        return self.regionList[index]

    def getRegionList(self):
        return self.regionList

    def EveryStrandIsN(self, listTemp, regionCount):
        n = round(len(listTemp) / regionCount)
        tbr = []
        for i in range(0, len(listTemp), n):
            tbr.append(len(listTemp[i:i + n]))

        return tbr



# 区域：
## 路段列表：即当前区域中包含的路段
## 起始路段概率字典及采样
## 终止路段概率字典及采样


class Region:
    def __init__(self, minx, miny, xIncrement, yIncrement, index):
        self.minX = minx
        self.minY = miny
        self.maxX = minx + xIncrement
        self.maxY = miny + yIncrement
        self.index = index
        self.region = Polygon([(self.minX, self.minY), (self.minX, self.maxY), (self.maxX, self.maxY), (self.maxX, self.minY)])
        self.areaRoadsList = []
        self.roadProbsDic = {}
        self.srcRoadProbDic ={}
        self.destRoadProbDic = {}

    def regionContain(self, roadID, intersectionPoints):
        road = LineString(intersectionPoints)
        # 如果路段的质心在当前区域，则认为路段属于这个区域
        # xy = road.centroid.coords[0]
        # if xy[0] >= self.minX and xy[0] <= self.maxX and xy[1] > self.minY and xy[1] <= self.maxY:
        if self.region.contains(road.centroid):
            self.areaRoadsList.append(roadID)
            return True
        return False

    def regionContainPoint(self,roadID, intersectionPoints):
        for xy in intersectionPoints:
            if self.region.contains(Point(xy)):
                self.areaRoadsList.append(roadID)
                return True
            return False


    def buildRoadProbsDic(self, db):
        for road in self.areaRoadsList:
            self.roadProbsDic[int(road)] = 0

        for cpath in db:
            for road in cpath:
                if int(road) in self.areaRoadsList:
                    self.roadProbsDic[int(road)] += 1
        sum = 0
        for v in self.roadProbsDic.values():
            sum += v

        if sum == 0:
            _LOGGER.info("a region do not contain any road")
            exit(0)

        for k, v in self.roadProbsDic.items():
            self.roadProbsDic[k] = v/sum
        return True

    # # TEST :
    # def buildSrcDestRoadProbsDic(self, db):
    #
    #     for road in self.areaRoadsList:
    #         self.srcRoadProbDic[int(road)] = 0
    #         self.destRoadProbDic[int(road)] = 0
    #
    #     for cpath in db:
    #         srcRoad = cpath[0]
    #         destRoad = cpath[-1]
    #         if int(srcRoad) in self.areaRoadsList:
    #             self.srcRoadProbDic[int(srcRoad)] += 1
    #
    #         if int(destRoad) in self.areaRoadsList:
    #             self.destRoadProbDic[int(destRoad)] += 1
    #
    #     srcSum = 0
    #     destSum = 0
    #     for v in self.srcRoadProbDic.values():
    #         srcSum += v
    #
    #     for v in self.destRoadProbDic.values():
    #         destSum += v
    #
    #     if srcSum == 0 or destSum == 0:
    #         _LOGGER.info("a region do not contain src or dest road segment")
    #         exit(1)
    #
    #     for k, v in self.srcRoadProbDic.items():
    #         self.srcRoadProbDic[k] = v/srcSum
    #
    #     for k, v in self.destRoadProbDic.items():
    #         self.destRoadProbDic[k] = v/destSum
    #
    #     return

    def getIndex(self):
        return self.index

    def inRegion(self, road):
        # if point[0] >= self.minX and point[0] <= self.maxX and point[1] >= self.minY and point[1] <= self.maxY:
        if int(road) in self.areaRoadsList:
            return True
        else:
            return False

    def sampleRoad(self):
        randomVal = np.random.random()
        totalSoFar = 0
        for k, v in self.roadProbsDic.items():
            totalSoFar += v
            if totalSoFar >= randomVal:
                return k
        _LOGGER.info("Error: Failed to sample Src and Dest Road")
        return None

    # def sampleSrcRoad(self):
    #     randomVal = np.random.random()
    #     totalSoFar = 0
    #     for k, v in self.srcRoadProbDic.items():
    #         totalSoFar += v
    #         if totalSoFar >= randomVal:
    #             return k
    #     _LOGGER.info("Error: Failed to sample Src and Dest Road")
    #     return None
    #
    # def sampledestRoad(self):
    #     randomVal = np.random.random()
    #     totalSoFar = 0
    #     for k, v in self.destRoadProbDic.items():
    #         totalSoFar += v
    #         if totalSoFar >= randomVal:
    #             return k
    #     _LOGGER.info("Error: Failed to sample Src and Dest Road")
    #     return None