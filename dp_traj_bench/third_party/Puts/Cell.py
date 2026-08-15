# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 8:34 下午
"""

from shapely.geometry import Polygon, Point
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


class Cell:
    def __init__(self, minx, miny, xIncrement, yIncrement, nm):
        self.minX = minx
        self.minY = miny
        self.maxX = minx + xIncrement
        self.maxY = miny + yIncrement
        self.region = Polygon([(self.minX, self.minY), (self.minX, self.maxY), (self.maxX, self.maxY), (self.maxX, self.minY)])
        self.centroid = [self.region.centroid.x, self.region.centroid.y]
        self.name = nm

    def inCell(self, p):
        # 如果路段的质心在当前区域，则认为路段属于这个区域
        # if self.region.contains(Point(p)):
        #     return True
        # return False
        xCoord = p[0]
        yCoord = p[1]
        if xCoord >= self.minX and xCoord <= self.maxX and yCoord >= self.minY and yCoord <= self.maxY:
            return True
        else:
            return False

    def getName(self):
        return self.name

    def toString(self):
        return self.name

    def getName(self):
        return self.name

    def equals(self, other):
        if self.getName() == other.getName():
            return True
        else:
            return False