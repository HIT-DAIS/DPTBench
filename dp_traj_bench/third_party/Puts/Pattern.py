# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/11/14 8:46 下午
"""
import logging
# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)

class Pattern:
    def __init__(self, elts: list):
        # elts is a list of cells
        self.cellInPattern = elts
        names = []
        for c in elts:
            names.append(c.getName())
        self.name = "{}".format(';'.join(names))

    def getName(self):
        return self.name


    def getSize(self):
        return len(self.cellInPattern)

    def getCellsInPattern(self):
        return self.cellInPattern

    def isEqual(self, other):
        if self.getSize() != other.getSize():
            return False
        for i in range(self.getSize()):
            if self.getCellsInPattern()[i] != other.getCellsInPattern()[i]:
                return False
        return True

    def equals(self, other):
        if other == None:
            return False
        if other == self:
            return True
        if not isinstance(other, Pattern):
            return False
        elif self.isEqual(other):
            return True
        else:
            return False