import java.util.ArrayList;
import java.util.List;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.HashSet;
import java.util.Set;

import org.apache.commons.math3.distribution.LaplaceDistribution;


public class SrcDestRoadSampler {
  // for query D(s, d) => determine src and dest road
  private HashMap<Long, ArrayList<Integer>> indexMap; // src&dest => List of TrajIndex
  private HashMap<Long, Integer> countMap; // src&dest => count
  private int total; // total count

  private long maxRoad;

  public SrcDestRoadSampler(RoadTrajDatabase roadDb, double privBudget) {
    maxRoad = roadDb.getMaxRoad();

    indexMap = new HashMap<Long, ArrayList<Integer>>();
    countMap = new HashMap<Long, Integer>();
    total = 0;

    // generate src-dest ToTraj
    ArrayList<Integer> valptr;
    for (int i = 0; i < roadDb.getSize(); ++i) {
      RoadTrajectory traj = roadDb.getTraj(i);
      int src = traj.getRoad(0);
      int dest = traj.getRoad(traj.getSize() - 1);
      long key = Util.calcKey(src, dest, maxRoad);
      valptr = indexMap.get(key);
      if (valptr == null) {
        valptr = new ArrayList<Integer>();
      }
      valptr.add(i);
      indexMap.put(key, valptr);
    }

    // calc src-dest count
    for (Long key : indexMap.keySet()) {
      int count = indexMap.get(key).size();
      countMap.put(key, count);
      total += count;
    }

    // add noise
    if (privBudget > 0) {
      total = 0;
      double eps = 1e-8;
      for (Long key : countMap.keySet()) {
        int noiseFreeCount = countMap.get(key);
        LaplaceDistribution ld = new LaplaceDistribution(0, 1.0 / privBudget);
        double noisyCount = noiseFreeCount + ld.sample();
        if (noisyCount < 0) {
          noisyCount = eps;
        }
        int count = (int) Math.round(noisyCount);
        countMap.put(key, count); // put the noisy value back in
        total += count;
      }
    }
  }

  public int queryCount(int src, int dest) {
    long key = Util.calcKey(src, dest, maxRoad);
    int count = countMap.get(key);
    return count;
  }

  public double queryDistribution(int src, int dest) {
    int count = queryCount(src, dest);
    double dist = 1.0 * count / total;
    return dist;
  }

  public int[] sample() {
    int[] tbr = new int[2]; // pos 0 is start road, pos 1 is end road
		double randomVal = new Random().nextDouble();
		double totalSoFar = 0;
    for (Long key : countMap.keySet()) {
      int src = (int)(key / this.maxRoad);
      int dest = (int)(key % this.maxRoad);
      double dist = queryDistribution(src, dest);
      totalSoFar += dist;
      if (totalSoFar >= randomVal) {
        tbr[0] = src;
        tbr[1] = dest;
        return tbr;
      }
    }
		return tbr;
  }

  public HashMap<Long, ArrayList<Integer>> getIndexMap() {
    return this.indexMap;
  }
}
