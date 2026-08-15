# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 6:59 下午
"""
import random
import numpy as np
from shapely.geometry import Point, LineString
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class Query:
    def __init__(self, minX, maxX, minY, maxY, radius=3.0):

        self.centerX = random.random() * (maxX - minX) + minX
        self.centerY = random.random() * (maxY - minY) + minY

        if (maxX - minX) > (maxY - minY):
            largerDiff = maxX - minX
        else:
            largerDiff = maxY - minY

        # set the radiu of query (dataset-dependent, based on observations)
        self.radius = largerDiff / radius
        # 直接调用包去判断点是不是在范围内更快，3倍左右
        self.Query = Point(self.centerX, self.centerY).buffer(self.radius)

    def evaluateQueryOnTraj(self, t: list):
        # input t is a list of point coords
        if len(t) >= 2:
            traj = LineString(t)
        else:
            traj = Point(t)
        if self.Query.intersects(traj):
            return True
        return False

    def evaluateQueryOnTrajDatabase(self, dataset:list):
        tbr = 0
        for t in dataset:
            if self.evaluateQueryOnTraj(t):
                tbr += 1
        return tbr

    def evaluateQueryOnDatabase(self, dataset: list):
        # input dataset is a list of LineString
        # trajectory is a list of coords
        tbr = 0
        # for t in dataset:
        #     if self.evaluateQueryOnTraj(t):
        #         tbr += 1
        for t in dataset:
            if self.Query.intersects(LineString(t)):
                tbr += 1
        return tbr

    def eucDistance(self, p1x, p1y, p2x, p2y):
        return np.sqrt((p2x - p1x) * (p2x - p1x) + (p2y - p1y) * (p2y - p1y))


    def evaluateQueryLocation(self, dataset:list):
        tbr = 0
        for d in dataset:
            p = Point(d)
            if self.Query.intersects(p):
                tbr += 1

        return tbr




class LengthQuery:
    def __init__(self, type='max'):
        self.type = type
        self.meter2latlon = (0.00001141 + 0.00000899)/2

    def evaluateQueryOnDatabase(self, dataset:list):
        result_length = None
        if self.type == 'max':
            result_length = -1
            for t in dataset:
                distance = LineString(t).length
                if result_length < distance:
                    result_length = distance

        elif self.type == 'min':
            result_length = 9999999
            for t in dataset:
                distance = LineString(t).length
                if result_length > distance:
                    result_length = distance
        elif self.type == 'mean':
            total_length = 0
            for t in dataset:
                distance = LineString(t).length
                total_length += distance
            result_length = total_length / len(dataset)

        return result_length / self.meter2latlon