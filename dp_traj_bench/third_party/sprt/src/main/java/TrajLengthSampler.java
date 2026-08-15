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


public class TrajLengthSampler {
  private long maxRoad;

  private HashMap<Long, HashMap<Integer, Double>> lenCountMap; // src&dest => len => count
  private HashMap<Long, Double> totalCountMap; // src&dest => total count

  public TrajLengthSampler(RoadTrajDatabase roadDb, 
          SrcDestRoadSampler sdSampler, double privBudget) {
    maxRoad = roadDb.getMaxRoad(); 
    lenCountMap = new HashMap<Long, HashMap<Integer, Double>>();
    totalCountMap = new HashMap<Long, Double>();

    HashMap<Long, ArrayList<Integer>> indexMap = sdSampler.getIndexMap();
    for (Long key : indexMap.keySet()) {
      HashMap<Integer, Double> specificLenCount = new HashMap<Integer, Double>();
      ArrayList<Integer> trajIndexes = indexMap.get(key);
      double totalCount = (double)trajIndexes.size();
      for (int index : trajIndexes) {
        int count = roadDb.getTraj(index).getSize();
        if (specificLenCount.containsKey(count) == false) {
          specificLenCount.put(count, 0.0);
        }
        specificLenCount.put(count, specificLenCount.get(count) + 1.0);
      }

      // add noise
      if (privBudget > 0) {
        totalCount = 0;
        double eps = 1e-7;
        for (int len : specificLenCount.keySet()) {
          double noiseFreeCount = specificLenCount.get(len);
          LaplaceDistribution ld = new LaplaceDistribution(0, 1.0 / privBudget);
          double noisyCount = noiseFreeCount + ld.sample();
          double count = -1;
          if (noisyCount < 0) {
            count = eps;
          } else {
            count = Math.round(noisyCount);
          }
          specificLenCount.put(len, count); // put the noisy value back in
          totalCount += count;
        }
      }

      lenCountMap.put(key, specificLenCount);
      totalCountMap.put(key, totalCount);
    }
  }

  public int sample(int srcRoad, int destRoad) {
    long key = Util.calcKey(srcRoad, destRoad, maxRoad);
    HashMap<Integer, Double> specificLenCount = lenCountMap.get(key);
    double total = totalCountMap.get(key);
    
    double randomVal = new Random().nextDouble();
		double totalSoFar = 0;
    for (int len : specificLenCount.keySet()) {
      double dist = 1.0 * specificLenCount.get(len) / total;
      // System.out.format("[sample n] total: %f, dist: %f\n", total, dist);
      totalSoFar += dist;
      if (totalSoFar >= randomVal) {
        return len;
      }
    }

    System.out.format("[sample n] Failed to sample n, totalSoFar: %f\n", totalSoFar);
    return -1;
  }
}
