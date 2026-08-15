# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/12/17 10:01 上午
"""
import argparse
from TrajectorySynthesizer import *
import logging
from utils import saveSynDB
from GlobalDatabase import GlobalDatabase
from SrcDestRegionsSample import SrcDestRegionsSample
from RoadTransitionMatrix import RoadTransitionMatrix
from RoadSpeedSample import RoadSpeedSample
import time

# log configure
_LOGGER = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M',
    level=logging.INFO)


if __name__ == '__main__':
    parser = argparse.ArgumentParser("Location Privacy Config")
    parser.add_argument(
        "--dataset",
        type=str,
        default='Ucar',
        help="Data type. (default: %(default)s")
    parser.add_argument(
        "--original_data",
        type=str,
        default="Dataset/Ucar/",
        help="Path to original data. (default: %(default)s")
    parser.add_argument(
        "--matched_data",
        type=str,
        default="./Dataset/Ucar/",
        help="Path to processed data. (default: %(default)s")
    parser.add_argument(
        "--road_network",
        type=str,
        default="./Dataset/Ucar/",
        help="Path to processed data. (default: %(default)s")
    parser.add_argument(
        "--output_path",
        type=str,
        default="./SyntheticDataset/Ucar/Test/",
        help="Path to Output data. (default: %(default)s")
    parser.add_argument(
        "--speed_bins",
        type=int,
        default=5,
        help="number of speed bins. (default: %(default)")
    parser.add_argument(
        "--sum_epsilon",
        "-se",
        type=float,
        default=1.0,
        help="Privacy budget. (default: %(default)f")
    parser.add_argument(
        "--epsilon1",
        "-e1",
        type=float,
        default=3.3,
        help="Privacy budget for Trip. (default: %(default)f")
    parser.add_argument(
        "--epsilon2",
        "-e2",
        type=float,
        default=3.4,
        help="Privacy budget for Transition Matrix. (default: %(default)f")
    parser.add_argument(
        "--epsilon3",
        "-e3",
        type=float,
        default=3.3,
        help="Privacy budget for Road Speed. (default: %(default)f")
    parser.add_argument(
        "--regioncount",
        "-rc",
        type=int,
        default=6,
        help="Privacy budget for Road Speed. (default: %(default)f")
    parser.add_argument(
        "--safeValue",
        "-sf",
        type=float,
        default=1.5,
        help="Privacy budget for Road Speed. (default: %(default)f")
    parser.add_argument(
        "--mulprocesses",
        "-mp",
        type=bool,
        default=False,
        help="Privacy budget for Road Speed. (default: %(default)f")

    start = time.time()

    args = parser.parse_args()
    _LOGGER.info(args)
    # Part 1: Parameters.
    # parameters:
    totalEpsilon = args.sum_epsilon
    sum_weights = args.epsilon1 + args.epsilon2 + args.epsilon3
    epsilonAllocation = [args.epsilon1 / sum_weights, args.epsilon2 / sum_weights, args.epsilon3 / sum_weights]
    _LOGGER.info("the sum of weights is {}.".format(sum(epsilonAllocation)))
    epsilon = [x * totalEpsilon for x in epsilonAllocation]
    _LOGGER.info(
        "The sum of privacy budget is {} : Trip -> {}, Transition Matrix -> {}, Speed -> {}".format(
            totalEpsilon, epsilon[0], epsilon[1], epsilon[2]))

    # Input Data
    # raw_gps = os.path.join(args.original_data, "gps.0")
    matched_gps = os.path.join(args.matched_data, "pgeom.50000")
    cpath_data = os.path.join(args.matched_data, "cpath.50000")
    opath_data = os.path.join(args.matched_data, "opath.50000")
    road_geometry = os.path.join(args.road_network, "geometry.txt")
    shortestLengthMatrix = os.path.join(args.road_network, "shortestLengthM_50000.npy")
    # Part 2: Read data and Build database

    globalDB = GlobalDatabase(
        matchedGPSFile=matched_gps,
        cpathDataFile=cpath_data,
        opathDataFile=opath_data,
        roadGeometryFile=road_geometry,
        regionCount=args.regioncount,
        shortestLengthFile=shortestLengthMatrix)

    # Part 3: Generate synthetic trajectory database
    # \epsilon-differential privacy and location attack resistance

    # Step 1: Build Trip (starting and ending road segment pairs)
    sdRoadSampler = SrcDestRegionsSample(globalDB, epsilon[0])
    _LOGGER.info("Trip Distribution Construction Success.")

    # Step 2: Build Markov Transition Matrix to generate road sequence
    noisyTransMatrix = RoadTransitionMatrix(globalDB, epsilon[1])
    _LOGGER.info("Road Transition Matrix Construction Success.")

    # Step 3: Build speed distribution for each road
    # if max speed is 80km/h -> 0.72gps/h ->0.0002gps/s
    # if max speed is 120km/h -> 1.08gps/h -> 0.0003gps/s
    minspeed = 0
    maxspeed = 0
    if args.dataset == 'Didi':
        maxspeed = 4*0.0003
    elif args.dataset == 'Ucar':
        maxspeed = 7*0.0003
    roadSpeedSampler = RoadSpeedSample(globalDB, args.speed_bins, minspeed, maxspeed, epsilon[2])
    _LOGGER.info("Road Speed Distribution Construction Success.")

    # finally, construct generator
    # road sequence generator
    roadSequenceGenerator = RoadSequenceGenerator(sdRoadSampler, noisyTransMatrix, globalDB, args.safeValue, args.mulprocesses)
    # generate road sequence
    synRoads = roadSequenceGenerator.getsyntheticRoadDB()

    # trajectory point generator
    trajectoryGenerator = TrajectoryPointGenerator(roadSpeedSampler, globalDB, synRoads, args.mulprocesses)
    synTrajDb = trajectoryGenerator.getsyntheticTrajectoryDB()

    _LOGGER.info("Synthetic Trajectories Generated Success.")
    # save
    filename = "sf{}-rc{}-eps{}-{}-{}-{}.{}".format(args.safeValue, args.regioncount, totalEpsilon, epsilon[0], epsilon[1], epsilon[2], args.dataset)
    # filename = "{}.syn".format(totalEpsilon)
    # filename = "synDB.200"
    saveSynDB(os.path.join(args.output_path, filename), synTrajDb)
    _LOGGER.info("Writen Success.")
    end = time.time()
    c = end - start
    _LOGGER.info("All Completed Success and Runing Time is {}".format(c))
