# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/12/16 8:30 下午
"""
from GlobalDatabase import RoadGeometry, GlobalDatabase
from SrcDestRegionsSample import SrcDestRegionsSample
from RoadTransitionMatrix import RoadTransitionMatrix
from SrcDestLengthSample import  SrcDestLengthSample
from RoadSpeedSample import RoadSpeedSample
from shapely.geometry import LineString, Point
import random
import multiprocessing
from multiprocessing import Pool
from tqdm import tqdm
import numpy as np
import math
import os
import logging
import torch


# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

class RoadSequenceGenerator:
    def __init__(self, sdRoadSampler: SrcDestRegionsSample,
        noisyTransMatrix: RoadTransitionMatrix,
        globalDB:GlobalDatabase, safeValue=1.5, MulProcesses = False):
        # Part 3.1 Generate road sequence
        # 1. Precompute maxStep-order Markov matrix
        self.desiredNumberOfTrajectories = globalDB.getMatchedGPSDatabase().getSize()
        # self.desiredNumberOfTrajectories = 100
        self.usedRoad = globalDB.getCpathDatabase().getusedRoad()
        self.roadErrorCount = 0
        self.unAdjaceRoadTransitionMatrix = noisyTransMatrix.getunAdjaceRoadTransitionMatrix()
        self.maxSteps = globalDB.getCpathDatabase().getMaxRoadSequenceLength()
        # 尝试用GPU去计算矩阵
        self.transitionProbsMatrixs = self.precomputeMarkov(noisyTransMatrix.getnoisyRoadTransitionProbsMatrix(), self.maxSteps)
        self.srcDestLengthSampler = SrcDestLengthSample(globalDB, self.transitionProbsMatrixs, safeValue)
        self.adjacRoadDic = globalDB.getRoadGeometry().getAdjacentRoad()

        _LOGGER.info("Start to Generate Synthetic Road Sequence!")
        if MulProcesses == False:
            self.syntheticRoadDB = self.generatedSyntheticRoadSequence(sdRoadSampler)
        else:
            self.syntheticRoadDB = self.generatedSyntheticRoadSequencewithMulprocesses(sdRoadSampler)

    def getsyntheticRoadDB(self):
        return self.syntheticRoadDB

    def list_of_groups(self, init_list, children_list_len):
        list_of_groups = zip(*(iter(init_list),) * children_list_len)
        end_list = [list(i) for i in list_of_groups]
        count = len(init_list) % children_list_len
        end_list.append(init_list[-count:]) if count != 0 else end_list
        return end_list

    def generatedSyntheticRoadSequence(self, sdRoadSampler):
        syntheticRoadDB = []
        for i in tqdm(range(self.desiredNumberOfTrajectories), ncols=80):
            oneSynRoadTraj = self.generatedOneSyntheticRoadSequence(sdRoadSampler)
            syntheticRoadDB.append(oneSynRoadTraj)
        _LOGGER.info("Error Count is {}".format(self.roadErrorCount))
        _LOGGER.info("Generated Synthetic Road Sequence Succ!")
        return syntheticRoadDB

    def generatedSyntheticRoadSequencewithMulprocesses(self, sdRoadSampler):
        syntheticRoadDB = []
        result = []
        pool = Pool(processes=8)
        for i in tqdm(range(self.desiredNumberOfTrajectories)):
            result.append(pool.apply_async(self.generatedOneSyntheticRoadSequence,
                                           args=(sdRoadSampler,)
                                           ))

            # _LOGGER.info("{}/{}".format(i, self.desiredNumberOfTrajectories))
        pool.close()
        pool.join()
        for t in result:
            syntheticRoadDB.append(t.get())
        _LOGGER.info("Generated Synthetic Road Sequence Succ!")
        return syntheticRoadDB

    def generatedOneSyntheticRoadSequence(self, sdRoadSampler):

        UNGenerated = True
        oneSynRoadTraj =[]
        while UNGenerated:
            oneSynRoadTraj = []
            roadError = False
            src, dest = sdRoadSampler.sample()
            src_dest = "{}:{}".format(src, dest)
            # 注意，如果步长是从转移矩阵获得，那么
            steps = self.srcDestLengthSampler.samplesrcDestDurationProbforindex(src_dest)

            # Test
            # steps = self.srcDestLengthSampler.testsample(src_dest)

            # DEBUG:
            if steps == None:
                self.roadErrorCount += 1
                continue
            oneSynRoadTraj.append(src)
            for i in range(steps - 1)[1:]:
                preRoad = oneSynRoadTraj[i - 1]
                eventualRoad = dest
                stepsToEventual = steps - i - 1
                step1Matrix = self.transitionProbsMatrixs[1]
                stepNmaxtrix = self.transitionProbsMatrixs[stepsToEventual]
                candidateRoads = self.adjacRoadDic[preRoad]
                currRoad = self.findWithMarkov(preRoad, eventualRoad, step1Matrix, stepNmaxtrix, candidateRoads)

                # DEBUG:
                if currRoad == None:
                    roadError = True
                    break
                oneSynRoadTraj.append(currRoad)
            if roadError == True:
                self.roadErrorCount += 1
                continue

            oneSynRoadTraj.append(dest)
            UNGenerated = False
        return oneSynRoadTraj

    def getSyntheticRoadSequences(self):
        return self.syntheticRoadDB

    def precomputeMarkov(self, oneStepMatrix, maxStep):
        # tbR = []
        # tbR.append(oneStepMatrix)  # 占位置
        # tbR.append(oneStepMatrix)  # 1-step Matrix
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        if device == "cuda:0":
            _LOGGER.info("Using Cupy.")
            import cupy as cp

        tbR = np.zeros((maxStep + 1, len(self.usedRoad), len(self.usedRoad)))
        tbR[0] = oneStepMatrix
        tbR[1] = oneStepMatrix
        if device == "cuda:0":
            oneStepMatrix = cp.asarray(oneStepMatrix)
        # 0位置为占位置符号，所以有总步长+1个矩阵
        for i in tqdm(range(maxStep + 1)[2:]):
            preStepMatrix = tbR[i - 1]
            # preStepMatrix = cp.asarray(preStepMatrix)
            # currStepMatrix = cp.dot(preStepMatrix, oneStepMatrix)
            if device == "cuda:0":
                preStepMatrix = cp.asarray(preStepMatrix)
                currStepMatrix = cp.dot(preStepMatrix, oneStepMatrix)
                tbR[i] = cp.asnumpy(currStepMatrix)
            else:
                currStepMatrix = np.dot(preStepMatrix, oneStepMatrix)
                tbR[i] = currStepMatrix
            # tbR.append(cp.asnumpy(currStepMatrix))
            # tbR.append(currStepMatrix)

        _LOGGER.info("{} Transition Matrixs Construction.".format(maxStep+1))
        return tbR

    def findWithMarkov(self, preRoad, eventualRoad, step1Matrix, stepNmaxtrix, candidateRoads):
        candidateProbs = {}
        sumProbs = 0
        for candidateRoad in candidateRoads:
            prob1 = step1Matrix[preRoad][candidateRoad]
            prob2 = stepNmaxtrix[candidateRoad][eventualRoad]
            candProb = prob1 * prob2
            sumProbs += candProb
            candidateProbs[candidateRoad] = candProb
            # Debug

        # Sample a candidate road
        if sumProbs != 0:
            for candidateRoad, prob in candidateProbs.items():
                candidateProbs[candidateRoad] = prob/sumProbs
            randomVal = np.random.random()
            sennSoFar = 0
            for candidateRoad, prob in candidateProbs.items():
                sennSoFar = sennSoFar + prob
                if sennSoFar >= randomVal:
                    return candidateRoad
        return None

class TrajectoryPointGenerator:
    def __init__(self, roadSpeedSampler: RoadSpeedSample, globalDB: GlobalDatabase, syntheticRoadDB: list, MulProcesses=False):
        self.aveSpeed = roadSpeedSampler.getAverageSpeed()
        self.desiredNumberOfTrajectories = len(syntheticRoadDB)
        if MulProcesses == False:
            self.syntheticTrajectoryDB = self.generatedTrajetoryPointDB(roadSpeedSampler, globalDB, syntheticRoadDB)
        else:
            self.syntheticTrajectoryDB = self.generatedTrajetoryPointDBwithMulprocesses(roadSpeedSampler, globalDB, syntheticRoadDB)

    def getsyntheticTrajectoryDB(self):
        return self.syntheticTrajectoryDB

    def generatedTrajetoryPointDB(self, roadSpeedSampler: RoadSpeedSample, globalDB: GlobalDatabase, syntheticRoadDB):
        syntehticTrajectoryDB = []
        for i in tqdm(range(self.desiredNumberOfTrajectories), ncols=80):
            synGpsTraj = self.generatedOneTrajetoryPoint(roadSpeedSampler, globalDB, syntheticRoadDB[i])
            syntehticTrajectoryDB.append(synGpsTraj)
        _LOGGER.info("syntehtic Trajectory Generated Succ.")
        return syntehticTrajectoryDB

    def generatedTrajetoryPointDBwithMulprocesses(self, roadSpeedSampler: RoadSpeedSample, globalDB: GlobalDatabase, syntheticRoadDB):
        syntehticTrajectoryDB = []
        result = []
        pool = Pool(processes=8)
        for roadSequence in tqdm(syntheticRoadDB):
            result.append(pool.apply_async(self.generatedOneTrajetoryPoint,
                                           args=(roadSpeedSampler,
                                                 globalDB,
                                                 roadSequence)
                                           ))
        pool.close()
        pool.join()
        for t in result:
            syntehticTrajectoryDB.append(t.get())
        _LOGGER.info("syntehtic Trajectory Generated Succ.")
        return syntehticTrajectoryDB

    def generatedOneTrajetoryPoint(self, roadSpeedSampler: RoadSpeedSample, globalDB: GlobalDatabase, roadSequence):

        # synGpsTraj = []
        # startPoint = self.randomSampleSrcDestPoint(globalDB.getRoadGeometry().getGeometry(roadSequence[0]))
        # endPoint = self.randomSampleSrcDestPoint(globalDB.getRoadGeometry().getGeometry(roadSequence[-1]))
        # startIntersection = self.getStartIntersection(startPoint, roadSequence, globalDB.getRoadGeometry())
        # endIntersection = self.getEndIntersection(endPoint, roadSequence, globalDB.getRoadGeometry())
        # synGpsTraj.append(startPoint)
        synGpsTraj = []

        # 2. build a whole intersections sequence, record the corresponding road for every intersections

        # intersectionsList = []
        # intersectionofRoad = []
        # for road in roadSequence:
        #     coordList = globalDB.getRoadGeometry().getGeometry(road)
        #     for coord in coordList:
        #         intersectionsList.append(coord)
        #         intersectionofRoad.append(road)

        # Debug:
        intersectionsList = []
        intersectionofRoad = []
        for i, cur_road in enumerate(roadSequence[1:]):
            cur_coordList = globalDB.getRoadGeometry().getGeometry(cur_road)
            cur_inters = []
            cur_roads = []
            for coord in cur_coordList:
                cur_inters.append(coord)
                cur_roads.append(cur_road)

            if i == 1:
                pre_road = roadSequence[i-1]
                pre_coordList = globalDB.getRoadGeometry().getGeometry(pre_road)
                pre_inters = []
                pre_roads = []
                for coord in pre_coordList:
                    pre_inters.append(coord)
                    pre_roads.append(pre_road)

                cat_inter = [x for x in pre_inters if x in cur_inters]
                if len(cat_inter) == 0:
                    intersectionsList = pre_inters + cur_inters
                    intersectionofRoad = pre_roads + cur_roads
                else:
                    pre_cat_index = pre_inters.index(cat_inter[0])
                    cur_cat_index = cur_inters.index(cat_inter[0])
                    intersectionsList = pre_inters[:pre_cat_index] + cur_inters[cur_cat_index:]
                    intersectionofRoad = pre_roads[:pre_cat_index] + cur_roads[cur_cat_index:]
            else:
                cat_inter = [x for x in intersectionsList if x in cur_inters]
                if len(cat_inter) == 0:
                    intersectionsList = intersectionsList + cur_inters
                    intersectionofRoad = intersectionofRoad + cur_roads
                else:
                    intersectionsList_cat_index = intersectionsList.index(cat_inter[0])
                    cur_cat_index = cur_inters.index(cat_inter[0])
                    intersectionsList = intersectionsList[:intersectionsList_cat_index] + cur_inters[cur_cat_index:]
                    intersectionofRoad = intersectionofRoad[:intersectionsList_cat_index] + cur_roads[cur_cat_index:]



        # roadPointsList = []
        # roadtoIndexList = []
        startPoint = self.randomSampleSrcDestPoint(intersectionsList[:2])
        endPoint = self.randomSampleSrcDestPoint(intersectionsList[-2:])
        # startIntersection = self.getStartIntersection(startPoint, roadSequence, globalDB.getRoadGeometry())
        # endIntersection = self.getEndIntersection(endPoint, roadSequence, globalDB.getRoadGeometry())
        startIntersection = intersectionsList[1]
        endIntersection = intersectionsList[-1]
        synGpsTraj.append(startPoint)


        # 3. generate synthetic trajectory point
        curIntersectionIndex = intersectionsList.index(startIntersection)
        endIntersectionIndex = intersectionsList.index(endIntersection)

        # 起点到第一个路口的距离
        curtonextdis = self.eucDistance(startPoint[0], startPoint[1], startIntersection[0], startIntersection[1])
        # 最后一个路口到最后一个点的距离
        finaltoenddis = self.eucDistance(endPoint[0], endPoint[1], endIntersection[0], endIntersection[1])
        # 总长度
        remainDistance = curtonextdis + self.getTrajsLength(
            intersectionsList[curIntersectionIndex:endIntersectionIndex + 1]) - finaltoenddis

        while synGpsTraj[-1] != endPoint:
            curRoad = intersectionofRoad[curIntersectionIndex]
            speed = roadSpeedSampler.sampleRoadSpeed(curRoad)

            # p_1始终是合成轨迹中最后一个点，计算p_1到终点的剩余距离
            p_1 = synGpsTraj[-1]

            # 如果速度小于剩余距离，根据速度在路段上生成轨迹点
            if speed < remainDistance:
                # 首先判断经过了几个路口,
                # 如果速度小于当前点到下一个路口的距离，则下一个轨迹点在当前位置点和下一个路口之间，且index保持不变
                if speed <= curtonextdis:
                    newGpsPoint = self.getPoint(p_1, intersectionsList[curIntersectionIndex], speed)
                # 否则，需先计算需要通过多少个路口
                else:
                    new_dis = 0
                    passedDistance = curtonextdis
                    while speed > passedDistance:
                        # 更新路口，直到speed不可以到达的下一个路口
                        curIntersectionIndex += 1
                        new_dis = self.eucDistance(intersectionsList[curIntersectionIndex - 1][0],
                                                   intersectionsList[curIntersectionIndex - 1][1],
                                                   intersectionsList[curIntersectionIndex][0],
                                                   intersectionsList[curIntersectionIndex][1])
                        passedDistance += new_dis
                    # 此时的index到达了该速度可以到的路段，记录当前位置与上一个路段的距离以生成新的轨迹点
                    # 计算上一个路口到当前位置点的距离
                    preIntersectiontocurPointDistance = new_dis - (passedDistance - speed)
                    newGpsPoint = self.getPoint(intersectionsList[curIntersectionIndex - 1],
                                                intersectionsList[curIntersectionIndex],
                                                preIntersectiontocurPointDistance)
            else:
                newGpsPoint = endPoint

            synGpsTraj.append(newGpsPoint)

            # 更新当前位置点，更新剩余距离
            # 如果两者之间隔着至少一个路段
            if curIntersectionIndex < endIntersectionIndex:
                # 起点到第一个路口的距离
                curtonextdis = self.eucDistance(newGpsPoint[0], newGpsPoint[1],
                                                intersectionsList[curIntersectionIndex][0],
                                                intersectionsList[curIntersectionIndex][1])
                # 最后一个路口到最后一个点的距离
                finaltoenddis = self.eucDistance(endPoint[0], endPoint[1], intersectionsList[endIntersectionIndex][0],
                                                 intersectionsList[endIntersectionIndex][1])
                # 总长度
                remainDistance = curtonextdis + self.getTrajsLength(
                    intersectionsList[curIntersectionIndex:endIntersectionIndex + 1]) - finaltoenddis
            # 如果两者在同一个路段
            elif curIntersectionIndex == endIntersectionIndex:
                curtonextdis = self.eucDistance(newGpsPoint[0], newGpsPoint[1], endPoint[0], endPoint[1])
                remainDistance = self.eucDistance(newGpsPoint[0], newGpsPoint[1], endPoint[0], endPoint[1])
                if self.eucDistance(newGpsPoint[0], newGpsPoint[1], endPoint[0], endPoint[1]) >= self.eucDistance(
                        newGpsPoint[0], newGpsPoint[1], intersectionsList[endIntersectionIndex][0],
                        intersectionsList[endIntersectionIndex][1]):
                    synGpsTraj[-1] = endPoint
            else:
                synGpsTraj[-1] = endPoint

        return synGpsTraj

    def randomSampleSrcDestPoint(self, roadPointList: list):
        if len(roadPointList) <= 2:
            p_1 = roadPointList[0]
            p_2 = roadPointList[1]

        else:
            index = np.random.randint(0, len(roadPointList)-1)
            p_1 = roadPointList[index]
            p_2 = roadPointList[index+1]

        if p_1 == p_2:
            return p_1
        distance = self.eucDistance(p_1[0], p_1[1], p_2[0], p_2[1])
        random_distance = random.uniform(0, distance)
        return self.getPoint(p_1, p_2, random_distance)

    def del_adjacent(self, alist):
        for i in range(len(alist) - 1, 0, -1):
            if alist[i] == alist[i - 1]:
                del alist[i]
        return alist

    def getPoint(self, point1, point2, distance):
        # p1 = list(point1.coords)[0]
        # p2 = list(point2.coords)[0]
        p1 = point1
        p2 = point2
        # p_distance = point1.distance(point2)
        p_distance = self.eucDistance(p1[0], p1[1], p2[0], p2[1])
        if p_distance < distance:
            # _LOGGER.info(
            #     "the distance less input distance, the distance between p1 and p2 is {}, input distance is {}".format(
            #         p_distance, distance))
            return p2
        # elif p_distance == 0:
        #     _LOGGER.info("the distance is 0")
        #     return None
        else:
            scale = distance / p_distance
            x = (p2[0] - p1[0]) * scale + p1[0]
            y = (p2[1] - p1[1]) * scale + p1[1]
            # x = (point2.x - point1.x) * scale + point1.x
            # y = (point2.y - point1.y) * scale + point1.y
            # newPoint = Point(x, y)
            newPoint = (x, y)
        return newPoint

    def getTrajsLength(self, coords : list):
        if len(coords) < 2:
            return 0
        # for i in range(len(coords)-1):
        #     length += self.eucDistance(coords[i][0], coords[i][1], coords[i+1][0], coords[i+1][1])
        return LineString(coords).length

    def eucDistance(self, p1x, p1y, p2x, p2y):
        return math.sqrt((p2x - p1x) * (p2x - p1x) + (p2y - p1y) * (p2y - p1y))

    def getStartIntersection(self, startPoint, roadSequence: list, roadGeomertyDB: RoadGeometry):
        # start point
        coords_list = roadGeomertyDB.getGeometry(roadSequence[0])
        _, intersection = self.getAdjIntersection(startPoint, coords_list)
        return intersection

    def getEndIntersection(self, endPoint, roadSequence: list, roadGeomertyDB: RoadGeometry):
        coords_list = roadGeomertyDB.getGeometry(roadSequence[-1])
        _, intersection = self.getAdjIntersection(endPoint, coords_list)
        return intersection

    def getAdjIntersection(self, p, intersections: list):
        index = -1
        min = float("inf")
        for i in range(len(intersections) - 1):
            # t = LineString((intersections[i], intersections[i+1]))
            # distance = Point(p).distance(t)
            distance = self.distanceToSegment(p[0], p[1], intersections[i][0], intersections[i][1], intersections[i + 1][0],
                                         intersections[i + 1][1])
            if distance < min:
                min = distance
                index = i
        return intersections[index], intersections[index + 1]

    def distanceToSegment(self, x3, y3, x1, y1, x2, y2):
        # p3 = Point(x3, y3)
        # p1 = Point(x1, y1)
        # p2 = Point(x2, y2)
        # xDelta = p2.x - p1.x
        # yDelta = p2.y - p1.y

        xDelta = x2 - x1
        yDelta = y2 - y1

        if xDelta == 0 and yDelta == 0:
            # _LOGGER.info("p1 and p2 cannot be the same point")
            return self.eucDistance(x3, y3, x2, y2)
            # exit(0)
        # u = ((p3.x - p1.x) * xDelta + (p3.y - p1.y) * yDelta) / \
        #     (xDelta * xDelta + yDelta * yDelta)
        u = ((x3 - x1) * xDelta + (y3 - y1) * yDelta) / (xDelta * xDelta + yDelta * yDelta)
        if u < 0:
            # closestPoint = p1
            closestPoint = (x1, y1)
        elif u > 1:
            # closestPoint = p2
            closestPoint = (x2, y2)
        else:
            # closestPoint = Point(p1.x + u * xDelta, p1.y + u * yDelta)
            closestPoint = (x1 + u * xDelta, y1 + u * yDelta)

        # return closestPoint.distance(p3)
        return self.eucDistance(closestPoint[0], closestPoint[1], x3, y3)