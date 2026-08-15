# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2022/11/24 16:50
"""
import argparse

import numpy as np
import math
from TrajectorySynthesizer import *
import logging
from utils import saveSynDB
from GlobalDatabase import GlobalDatabase
from SrcDestRegionsSample import SrcDestRegionsSample
from RoadTransitionMatrix import RoadTransitionMatrix
from RoadSpeedSample import RoadSpeedSample
import time
from Grid import Grid

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


m2lat = 0.00001
m2lon = 0.000009

class TGM:
    def __init__(self, data_path, _omega, _lambda, epsilon_1, epsilon_2):
        self.data = self.read_gps_data(data_path)
        self.n = len(self.data)
        self.epsilon_1 = epsilon_1
        self.epsilon_2 = epsilon_2
        dataMinX, dataMaxX, dataMinY, dataMaxY = self.getdataBoundaries()
        self.uniform_grid = Grid(_omega*_lambda, dataMinX, dataMaxX, dataMinY, dataMaxY)
        self.unAdjaceCellTransitionMatrix = self.uniform_grid.getunAdjaceCellTransitionMatrix()
        self.cell_list = self.uniform_grid.getCells()
        self.grid_dataset = self.convert_gps2grid()
        self.synthetic_dataset = self.perform_DP()

    def perform_DP(self):
        synthetic_dataset = []
        # get the first location with DP
        # construct EM probabilities
        EM_for_start_location_probabilies = self.EM_for_start_location(epsilon=self.epsilon_1/3)
        for i in range(self.n):
            synthetic_trajectory = []
            start_location = self.sample(EM_for_start_location_probabilies)
            synthetic_trajectory.append(start_location)
            synthetic_dataset.append(synthetic_trajectory)

        the = 0.0001
        current_index = 1
        mu = 0.707
        updated_epsilon = (2 * 2 * self.epsilon_1) / (3 * (current_index + 1) * (current_index + 2))
        while updated_epsilon > the:
            EM_for_current_probabilies = self.EM_for_inter_location(updated_epsilon, current_index-1)
            for i in tqdm(range(self.n)):
                # newloc - EM
                probabilies = EM_for_current_probabilies[synthetic_dataset[i][current_index-1]]
                current_location = self.sample(probabilies)

                # directed - LM
                current_location = self.update_current_location_with_LM(synthetic_dataset[i][current_index-1], current_location, mu, updated_epsilon)
                synthetic_dataset[i].append(current_location)

            current_index += 1
            updated_epsilon = (2*2*self.epsilon_1)/(3*(current_index+1)*(current_index+2))


        return self.grid2gps(synthetic_dataset)

    def grid2gps(self, dataset):
        new_dataset = []
        for traj in dataset:
            new_traj = []
            for cell_index in traj:
                new_traj.append(self.cell_list[cell_index].centroid)
            new_dataset.append(new_traj)
        return new_dataset



    def update_current_location_with_LM(self, pre_cell_index, current_cell_index, mu, epsilon):
        noise = np.random.laplace(loc=0, scale=1 / epsilon)
        new_mu = mu + noise
        dir = self.getDegree(pre_cell_index, current_cell_index)
        new_cell_index = None
        if dir < new_mu:
            new_cell_index = self.random_select_current_location(pre_cell_index, mu)
        else:
            new_cell_index = current_cell_index

        return new_cell_index

    def random_select_current_location(self, pre_cell_index, mu):
        for i, value in enumerate(self.unAdjaceCellTransitionMatrix[pre_cell_index]):
            if value == 1:
                dir = self.getDegree(pre_cell_index, i)
                if dir < mu:
                    return i
        return None


    def getDegree(self, pre_cell_index, current_cell_index):
        latA = self.cell_list[pre_cell_index].centroid[0]
        lonA = self.cell_list[pre_cell_index].centroid[1]

        latB = self.cell_list[current_cell_index].centroid[0]
        lonB = self.cell_list[current_cell_index].centroid[1]

        radLatA = math.radians(latA)
        radLonA = math.radians(lonA)
        radLatB = math.radians(latB)
        radLonB = math.radians(lonB)
        dLon = radLonB - radLonA
        y = math.sin(dLon) * math.cos(radLatB)
        x = math.cos(radLatA) * math.sin(radLatB) - math.sin(radLatA) * math.cos(radLatB) * math.cos(dLon)
        brng = math.degrees(math.atan2(y, x))
        brng = (brng + 360) % 360

        return math.cos(brng)



    def EM_for_inter_location(self, epsilon, current_index):
        # init Markov Probs
        utility_for_transition_matrix = np.zeros(shape=(len(self.cell_list), len(self.cell_list)))
        next_index = current_index + 1
        Delta_utility = 1
        # fill transition count
        for grid_trajectory in self.grid_dataset:
            if len(grid_trajectory) < next_index+1:
                continue
            curr_cell_index = grid_trajectory[current_index]
            next_cell_index = grid_trajectory[next_index]
            utility_for_transition_matrix[int(curr_cell_index)][int(next_cell_index)] += 1

        EM_for_current_location = np.power(np.e, -(epsilon * utility_for_transition_matrix)/(2 * Delta_utility))

        EM_for_current_location[self.unAdjaceCellTransitionMatrix == 0] = 0

        EM_probabilities_for_current_location = np.divide(EM_for_current_location, EM_for_current_location.sum(axis=1, keepdims=True), where=EM_for_current_location.sum(axis=1, keepdims=True) != 0)

        return EM_probabilities_for_current_location


    def EM_for_start_location(self, epsilon):
        # comput utilities for each start location
        utility_for_start_location = []
        for v_index in self.cell_list:
            v_count = 0
            for traj in self.grid_dataset:
                if traj[1] == v_index:
                    v_count += 1
            utility = v_count / len(self.grid_dataset)
            utility_for_start_location.append(utility)

        # DP mechanism - EM
        EM_for_start_location = []
        Delta_utility = 1
        for utility in utility_for_start_location:
            temp = np.power(np.e, -(epsilon*utility)/(2*Delta_utility))
            EM_for_start_location.append(temp)

        EM_for_start_location = np.array(EM_for_start_location)
        EM_probabilities_for_start_location = np.divide(EM_for_start_location, EM_for_start_location.sum())
        return EM_probabilities_for_start_location

    def sample(self, probabilies):
        # 根据概率，返回结果
        randomVal = np.random.random()
        totalSoFar = 0
        for index, probability in enumerate(probabilies):
            totalSoFar += probability
            if totalSoFar >= randomVal:
                return index
        return None

    def convert_gps2grid(self):
        grid_dataset = []

        for trajectory in self.data:
            grid_trajectory = []
            for location in trajectory:
                for cell in self.cell_list:
                    if cell.inCell(location):
                        grid_trajectory.append(cell)
                        continue
            grid_dataset.append(grid_trajectory)

        # implement missing location
        # new_grid_dataset = []
        # for grid_traj in grid_dataset:
        #     new_grid_traj = []
        #     update_flag = False
        #     for i in range(len(grid_traj)-1):
        #         if not self.uniform_grid.areAdjacent(grid_traj[i], grid_traj[i+1]):
        #             update_flag = True
        #             continue
        #     if update_flag:
        #         for i in range(len(grid_traj) - 1):
        #             if self.uniform_grid.areAdjacent(grid_traj[i], grid_traj[i + 1]):
        #                 new_grid_traj.append(grid_traj[i])
        #             else:
        #                 new_sub_grid_traj = self.uniform_grid.giveInterpolatedRoute(grid_traj[i], grid_traj[i + 1])
        #                 for j in range(len(new_sub_grid_traj)-1):
        #                     new_grid_traj.append(new_sub_grid_traj[j])
        #         new_grid_traj.append(grid_traj[-1])
        #
        #     else:
        #         new_grid_traj = grid_traj
        #
        #     new_grid_dataset.append(new_grid_traj)

        # cell -> index
        final_grid_dataset = []
        for new_grid_traj in grid_dataset:
            final_grid_traj = []
            for cell in new_grid_traj:
                for index, new_cell in enumerate(self.cell_list):
                    if cell == new_cell:
                        final_grid_traj.append(index)
                        continue
            final_grid_dataset.append(final_grid_traj)

        return final_grid_dataset

    def getdataBoundaries(self):
        dataMinX = float("+inf")
        dataMinY = float("+inf")
        dataMaxX = float("-inf")
        dataMaxY = float("-inf")
        # point[0] ~ x point[1] ~ y
        for traj in self.data:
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

    def read_gps_data(self, path):
        traj_list = []
        with open(path) as f:
            for index, line in enumerate(f):
                if line == '\n':
                    continue
                point_list = []
                p_list = line.split(';')
                for p_str in p_list:
                    p = p_str.split(',')
                    point_list.append((float(p[0]), float(p[1])))
                traj_list.append(point_list)
        return traj_list

    def get_synthetic_dataset(self):
        return self.synthetic_dataset

def saveSynDB(filename, content:list):
    count = 0
    with open(filename, 'w') as f:
        for line in content:
            f.write("#{}:\n".format(count))
            loc_list = []
            for p in line:
                loc_str = "{},{}".format(p[0], p[1])
                loc_list.append(loc_str)
            f.write(">0:{};\n".format(';'.join(loc_list)))
            count += 1
    return


if __name__ == '__main__':
    parser = argparse.ArgumentParser("Location Privacy Config")
    parser.add_argument(
        "--dataset",
        type=str,
        default='Ucar',
        help="Data type. (default: %(default)s")

    didi_input_path = "Dataset/Didi/pgeom.50000"
    didi_output_path = "SyntheticDataset/Didi/TGM"
    ucar_input_path = "Dataset/Ucar/pgeom.50000"
    ucar_output_path = "SyntheticDataset/Ucar/TGM"

    input_path = ucar_input_path
    output_path = ucar_output_path
    total_epsilon_list = [0.1, 0.5, 1.0, 2.0]
    weights = [0.5, 0.5]
    omega_list = [10, 7]
    lambda_list = [3, 4]
    for epsilon in tqdm(total_epsilon_list):
        epsilon_list = [epsilon*weights[0], epsilon*weights[1]]
        tgm = TGM(input_path, omega_list[1], lambda_list[1], epsilon_list[0], epsilon_list[1])
        synthetic_dataset = tgm.get_synthetic_dataset()
        saveSynDB(os.path.join(output_path, "ucar-eps-{}.tgm".format(epsilon)), synthetic_dataset)

