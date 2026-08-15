# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/10/31 2:29 下午
"""
import numpy as np
import logging
import sqlite3
from pqdict import PQDict
import multiprocessing
from multiprocessing import Manager
from tqdm import tqdm,trange
from RegionMap import RegionMap
import os

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class GlobalDatabase():
    def __init__(
            self,
            matchedGPSFile,
            cpathDataFile,
            opathDataFile,
            roadGeometryFile,
            regionCount,
            shortestLengthFile =None):
        self.cpathDB = CpathDatabase(cpathDataFile)
        self.notMatchIndexs = self.cpathDB.getnotMatchIndexs()
        self.usedRoads = self.cpathDB.getusedRoad()
        self.roadToIndexDic = self.cpathDB.getroadToIndexDic()
        self.indexToRoadDic = self.cpathDB.getIndextoRoadDic()
        self.opathDB = OpathDatabase(opathDataFile, self.notMatchIndexs, self.roadToIndexDic)
        self.matchedGPSDB = MatchedGPSDatabase(matchedGPSFile, self.notMatchIndexs)
        self.roadGeometryDB = RoadGeometry(roadGeometryFile, self.usedRoads, self.indexToRoadDic, shortestLengthFile)
        # 根据路段信息构建地图
        self.regionMap = self.buildRegionMap(regionCount)

        if self.matchedGPSDB.getSize() == self.cpathDB.getSize() and self.opathDB.getSize() == self.cpathDB.getSize():
            _LOGGER.info("consisent succ.")
        else:
            _LOGGER.info("Not consisent.")
            exit(0)

    #     # Test
    #     self.testDic = {}
    #     for traj, cpath in zip(self.matchedGPSDB.getTrajs(), self.cpathDB.getTrajs()):
    #         index = "{}:{}".format(cpath[0], cpath[-1])
    #         if index not in self.testDic.keys():
    #             self.testDic[index] = []
    #         src = traj[0]
    #         dest = traj[-1]
    #         self.testDic[index].append((src,dest))
    #
    # # Test
    # def testSrcDestPoint(self, index):
    #     content = self.testDic[index]
    #     r = np.random.randint(0,len(content))
    #     return content[r]
    def buildRegionMap(self, regionCount):
        dataMinX, dataMaxX, dataMinY, dataMaxY = self.getdataBoundaries()
        regionMap = RegionMap(dataMinX, dataMaxX, dataMinY, dataMaxY, regionCount, self.getRoadGeometry().getNewGeometry(), self.getCpathDatabase().getTrajs())
        return regionMap

    def getdataBoundaries(self):
        dataMinX = float("+inf")
        dataMinY = float("+inf")
        dataMaxX = float("-inf")
        dataMaxY = float("-inf")
        # point[0] ~ x point[1] ~ y
        for traj in self.getMatchedGPSDatabase().getTrajs():
            for point in traj:
                if dataMinX > point[0]:
                    dataMinX = point[0]
                if dataMaxX < point[0]:
                    dataMaxX = point[0]
                if dataMinY > point[1]:
                    dataMinY = point[1]
                if dataMaxY < point[1]:
                    dataMaxY = point[1]
        return dataMinX, dataMaxX, dataMinY, dataMaxY

        # 将没有map matching的原始gps数据删除，同时删除其他数据的空行
    def getRoadGeometry(self):
        return self.roadGeometryDB

    def getCpathDatabase(self):
        return self.cpathDB

    def getOpathDatabase(self):
        return self.opathDB

    def getMatchedGPSDatabase(self):
        return self.matchedGPSDB

    def getRegionMap(self):
        return self.regionMap



class RoadGeometry():
    def __init__(self, file, usedRoads=None, indexToRoadDic=None, shortestLengthM_file=None):
        # 读取所有的路网信息： 路段id：路口gps坐标 -> int -> float
        self.rawRoadsInformations = self.readGeometryFile(file)
        # 对路网进行重构，生成删除掉路网中没有使用的部分及不会使用的部分，例如自行车道，人行道等。
        # int -> float
        self.newRoadsInformations = self.buildnewRoadsInformations(usedRoads, indexToRoadDic)

        # 从路网结构去获取相邻路段信息
        # int -> int_list
        self.newadjacentRoadDic = self.buildAdjacentRoadDic()
        # 根据整个路网构建图，并得到使用的任意两个路段的最短路径
        self.shortestLengthMatrix = self.buildshortestLengthMatrix(shortestLengthM_file)

    def readGeometryFile(self, file):
        rawRoadsInformation = []
        with open(file) as f:
            for line in f:
                point_list = []
                p_list = line.strip("LINESTRING (").strip(")\n").replace(
                    ',', ';').replace(
                    '; ', ';').replace(
                    ' ', ',').split(';')
                for p_str in p_list:
                    p = p_str.split(',')
                    point_list.append((float(p[0]), float(p[1])))
                rawRoadsInformation.append(point_list)
        _LOGGER.info("Read {} Roads Map from file.".format(len(rawRoadsInformation)))
        return rawRoadsInformation

    def buildnewRoadsInformations(self, usedRoads, indexToRoadDic):
        if usedRoads == None and indexToRoadDic ==None:
            return self.rawRoadsInformations
        newRoadsInformations = []
        for i in range(len(usedRoads)):
            road = indexToRoadDic[i]
            newRoadsInformations.append(self.rawRoadsInformations[road])
        return newRoadsInformations

    def buildAdjacentRoadDic(self):
        adjacentRoadDic = {}
        intersectionSharedRoad = {}
        for index, intersections in enumerate(self.newRoadsInformations):
            for intersection in intersections:
                if intersection not in intersectionSharedRoad.keys():
                    intersectionSharedRoad[intersection] = set()
                intersectionSharedRoad[intersection].add(index)
        # 如果intersectionSharedRoad[intersection]>1，则表示intersection为其中几个路段的交叉路口
        for key, value in intersectionSharedRoad.items():
            if len(value)>1:
                for road in value:
                    if road not in adjacentRoadDic.keys():
                        adjacentRoadDic[road] = set()
                    for v in value:
                        if v != road:
                            adjacentRoadDic[road].add(v)
        _LOGGER.info("Obtain the Adjacent Road Dic.")
        return adjacentRoadDic


    # Dijkstra -> find the shortest trip between srcRoad and destRoad
    def buildshortestLengthMatrix(self, shortestLengthM_file = None):
        shortestLengthMatrix = np.zeros((len(self.newRoadsInformations), len(self.newRoadsInformations)))
        if shortestLengthM_file != None and os.path.exists(shortestLengthM_file):
            _LOGGER.info("Shortest Path file: {} exists.".format(shortestLengthM_file))
            shortestLengthMatrix = np.load(shortestLengthM_file)
        else:
            # 建立路网图结构模型
            graph = {}
            for i in range(len(self.newRoadsInformations)):
                graph[str(i)] = {}
                for r in self.newadjacentRoadDic[i]:
                    graph[str(i)][str(r)] = 1
            for i in trange(len(self.newRoadsInformations)):
                dist, pred = self.dijkstra(graph, str(i))
                for r, l in dist.items():
                    shortestLengthMatrix[i][int(r)] = l
            if shortestLengthM_file != None and not os.path.exists(shortestLengthM_file):
                 np.save(shortestLengthM_file, shortestLengthMatrix)
        return shortestLengthMatrix

    def dijkstra(self, G, start, end=None):
        '''
        dijkstra's algorithm determines the length from `start` to every other
        vertex in the graph.
        The graph argument `G` should be a dict indexed by nodes.  The value
        of each item `G[v]` should also a dict indexed by successor nodes.
        In other words, for any node `v`, `G[v]` is itself a dict, indexed
        by the successors of `v`.  For any directed edge `v -> w`, `G[v][w]`
        is the length of the edge from `v` to `w`.
            graph = {'a': {'b': 1},
                     'b': {'c': 2, 'b': 5},
                     'c': {'d': 1},
                     'd': {}}
        Returns two dicts, `dist` and `pred`:
            dist, pred = dijkstra(graph, start='a')

        `dist` is a dict mapping each node to its shortest distance from the
        specified starting node:
            assert dist == {'a': 0, 'c': 3, 'b': 1, 'd': 4}
        `pred` is a dict mapping each node to its predecessor node on the
        shortest path from the specified starting node:
            assert pred == {'b': 'a', 'c': 'b', 'd': 'c'}

        '''
        inf = float('inf')
        D = {start: 0}  # mapping of nodes to their dist from start
        Q = PQDict(D)  # priority queue for tracking min shortest path
        P = {}  # mapping of nodes to their direct predecessors
        U = set(G.keys())  # unexplored nodes

        while U:  # nodes yet to explore
            (v, d) = Q.popitem()  # node w/ min dist d on frontier
            D[v] = d  # est dijkstra greedy score
            U.remove(v)  # remove from unexplored
            if v == end: break

            # now consider the edges from v with an unexplored head -
            # we may need to update the dist of unexplored successors
            for w in G[v]:  # successors to v
                if w in U:  # then w is a frontier node
                    d = D[v] + G[v][w]  # dgs: dist of start -> v -> w
                    if d < Q.get(w, inf):
                        Q[w] = d  # set/update dgs
                        P[w] = v  # set/update predecessor
        return D, P

    def shortest_path(self, G, start, end):
        dist, pred = dijkstra(G, start, end)
        v = end
        path = [v]
        while v != start:
            v = pred[v]
            path.append(v)
        path.reverse()
        return path

    def getshortestLengthMatrix(self):
        return self.shortestLengthMatrix

    def getSize(self):
        return len(self.newRoadsInformations)

    def getGeometry(self, index):
        return self.newRoadsInformations[index]

    def getNewGeometry(self):
        return self.newRoadsInformations

    def getAdjacentRoad(self):
        return self.newadjacentRoadDic

class RawGPSDatabase():
    def __init__(self, file, notMatchIndexs):
        self.trajs = self.readrawGPSTrajFile(file, notMatchIndexs)

    def readrawGPSTrajFile(self, file, notMatchIndexs):
        Indexs = [x * 2 for x in notMatchIndexs] + \
            [x * 2 + 1 for x in notMatchIndexs]
        traj_list = []
        with open(file) as f:
            for index, line in enumerate(f):
                if index in Indexs:
                    continue
                if line.startswith("#"):
                    continue
                point_list = []
                p_list = line[3:-2].split(';')
                for p_str in p_list:
                    p = p_str.split(',')
                    point_list.append((float(p[0]), float(p[1])))
                if len(point_list) == 1:
                    _LOGGER.info(p_list)
                traj_list.append(point_list)

        _LOGGER.info(
            "Read {} GPS trajectories from file.".format(
                len(traj_list)))
        return traj_list

    def getTrajs(self):
        return self.trajs

    def getSize(self):
        return len(self.trajs)

    def getTraj(self, index):
        return self.trajs[index]


class MatchedGPSDatabase():
    def __init__(self, file, notMatchIndexs=None):
        self.trajs = self.readmatchedGPSTrajFile(file, notMatchIndexs)

    def readmatchedGPSTrajFile(self, file, notMatchIndexs):
        traj_list = []
        if notMatchIndexs == None:
            with open(file) as f:
                for index, line in enumerate(f):
                    if line == '\n':
                        continue
                    point_list = []
                    p_list = line.split(';')
                    for p_str in p_list:
                        p = p_str.split(',')
                        point_list.append((float(p[0]), float(p[1])))

                    traj_list.append(point_list)
        else:
            with open(file) as f:
                for index, line in enumerate(f):
                    if index in notMatchIndexs:
                        continue
                    point_list = []
                    p_list = line.split(';')
                    for p_str in p_list:
                        p = p_str.split(',')
                        point_list.append((float(p[0]), float(p[1])))
                    traj_list.append(point_list)
        _LOGGER.info(
            "Read {} matched GPS trajectories from file.".format(
                len(traj_list)))
        return traj_list

    def getTrajs(self):
        return self.trajs

    def getSize(self):
        return len(self.trajs)

    def getTraj(self, index):
        return self.trajs[index]

class CpathDatabase():
    def __init__(self, file, num=None):
        # 记录不可用轨迹标签。
        self.notMatchIndexs = []
        self.rawRoadSequenceDB = self.readRoadTrajFile(file, num)
        self.usedRoads = self.readUsedRoads()

        self.newRoads = list(range(len(self.usedRoads)))
        # int to int 编码器:
        # indexToRoadDic: key : int(newRoad id) to value : int(rawRoad id)
        # roadToIndexDic: key : int(rawRoad id) to value : int(newRoad id)
        self.indexToRoadDic, self.roadToIndexDic = self.buildroadtoindexDic()
        # 编码后的路段序列集合
        self.newRoadSequenceDB = self.convertRoadtoIndex()
        self.maxLengthMatrix = self.buildsmaxLengthMatrix()

        # self.unconroads = self.convertIndextoRoad(self.roads)

    def readRoadTrajFile(self, file, num=None):
        road_list = []
        with open(file) as f:
            for index, line in enumerate(f):
                # 如果为空行，或者这一行只有一个值(opath),则记录并跳过。
                if line in ['\n', '\r\n'] or len(line.split(',')) == 1:
                    self.notMatchIndexs.append(index)
                    continue
                road_list.append(line.strip('\n').split(','))
                if num is not None and len(road_list) >= num:
                    break
        _LOGGER.info("Read {} Road sequence from file.".format(len(road_list)))
        return road_list

    def readUsedRoads(self):
        usedRoad = []
        trajList = self.rawRoadSequenceDB
        for roadList in trajList:
            for road in roadList:
                # road : str
                if road not in usedRoad:
                    usedRoad.append(road)
        usedRoad = [int(x) for x in usedRoad]
        _LOGGER.info(
            "The number of used road segments : {}".format(len(usedRoad)))
        return sorted(usedRoad)

        # 建立两个字典：indextoroaddic： key：可用路段id，value：原始路段id
        # roadtoindexdic： key：原始路段id， value：可用路段id

    def buildroadtoindexDic(self):
        # int to int
        indextoroaddic = {}
        for i in range(len(self.usedRoads)):
            indextoroaddic[i] = self.usedRoads[i]
        roadtoindexdic = {v: k for k, v in indextoroaddic.items()}
        return indextoroaddic, roadtoindexdic

    def convertRoadtoIndex(self):
        newRoadSequences = []
        for roadSequence in self.rawRoadSequenceDB:
            roads = []
            for road in roadSequence:
                roads.append(str(self.roadToIndexDic[int(road)]))
            newRoadSequences.append(roads)
        return newRoadSequences

    def buildsmaxLengthMatrix(self):
        maxLengthMatrix = np.zeros((len(self.usedRoads), len(self.usedRoads)))
        for roadSequence in self.newRoadSequenceDB:
            if len(roadSequence) > maxLengthMatrix[int(roadSequence[0])][int(roadSequence[-1])]:
                maxLengthMatrix[int(roadSequence[0])][int(roadSequence[-1])] = len(roadSequence)
        return maxLengthMatrix

    def getMaxLengthMatrix(self):
        return self.maxLengthMatrix

    def getSize(self):
        return len(self.newRoadSequenceDB)

    def getTraj(self, index):
        return self.newRoadSequenceDB[index]

    def getTrajs(self):
        return self.newRoadSequenceDB

    def getnotMatchIndexs(self):
        return self.notMatchIndexs

    def getusedRoad(self):
        return self.newRoads

    def getroadToIndexDic(self):
        return self.roadToIndexDic

    def getIndextoRoadDic(self):
        return self.indexToRoadDic

    def getMaxRoadSequenceLength(self):
        maxLength =0
        for roadSequence in self.newRoadSequenceDB:
            if maxLength < len(roadSequence):
                maxLength = len(roadSequence)
        return maxLength



class OpathDatabase():
    def __init__(self, file, notMatchIndexs = None, roadToIndexDic = None):
        self.rawRoadSequenceDB = self.readRoadTrajFile(file, notMatchIndexs)
        self.newRoadSequenceDB = self.convertRoadtoIndex(roadToIndexDic)

    def readRoadTrajFile(self, file, notMatchIndexs):
        road_list = []
        if notMatchIndexs == None:
            with open(file) as f:
                for index, line in enumerate(f):
                    road_list.append(line.strip('\n').split(','))
        else:
            with open(file) as f:
                for index, line in enumerate(f):
                    # 如果为空行，或者这一行只有一个值(cpath),则记录并跳过。
                    if index in notMatchIndexs:
                        continue
                    road_list.append(line.strip('\n').split(','))
        _LOGGER.info("Read {} Road sequence from file.".format(len(road_list)))
        return road_list

    def convertRoadtoIndex(self, roadToIndexDic):
        if roadToIndexDic == None:
            return self.rawRoadSequenceDB

        newRoadSequenceDB = []
        for roadSequence in self.rawRoadSequenceDB:
            roads = []
            for road in roadSequence:
                roads.append(str(roadToIndexDic[int(road)]))
            newRoadSequenceDB.append(roads)
        return newRoadSequenceDB

    def getSize(self):
        return len(self.newRoadSequenceDB)

    def getTraj(self, index):
        return self.newRoadSequenceDB[index]

    def getTrajs(self):
        return self.newRoadSequenceDB


class SensitiveDatabase():
    def __init__(self, file):
        self.sensitivePois = self.readSensitivePoiFile(file)

    def readSensitivePoiFile(self, file):
        conn = sqlite3.connect(file)
        c = conn.cursor()
        cursor = c.execute("SELECT name, type, address, location from poi")
        pois = []
        for row in cursor:
            pois.append(row)
        _LOGGER.info("Read {} POI information from file.".format(len(pois)))
        c.close()
        conn.close()
        return pois

    def getSize(self):
        return len(self.sensitivePois)

    def getPoi(self, index):
        return self.sensitivePois[index]

    def addPoi(self, newPoi, index=-1):
        if index == -1:
            self.sensitivePois.append(newPoi)
        else:
            self.sensitivePois.insert(newPoi, index)
