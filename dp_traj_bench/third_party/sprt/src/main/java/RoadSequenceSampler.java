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


public class RoadSequenceSampler {
  RoadTrajDatabase roadDb;

  private HashMap<Long, HashMap<Long, ArrayList<Integer>>> indexMap; // src&dest(cell) => road-sequence => list od trajs
  private HashMap<Long, HashMap<Long, Double>> countMap; // src&dest(cell) => road-sequeue => count
  private HashMap<Long, Double> totalCountMap; // src&dest(cell) => count

  private HashMap<Long, HashMap<Long, Integer>> maxN;
  private HashMap<Long, HashMap<Long, Integer>> minN;

  // copy from SrcDestCellSampler
  private ArrayList<SubCell> usedCellList;
  private HashMap<SubCell, Integer> usedCellMap; // cell => index in usedCellList
  private long usedCellSize; // for hash

  private int hashBase1 = 101;
  private int hashBase2 = 19260817;

  public RoadSequenceSampler(SrcDestCellSampler srcDestCellSampler,
          RoadTrajDatabase roadDb, GpsTrajDatabase gpsDb, 
          Grid grid, double privBudget) {
    this.roadDb = roadDb;
    usedCellList = srcDestCellSampler.getUsedCellList();
    usedCellMap = srcDestCellSampler.getUsedCellMap();
    usedCellSize = usedCellList.size();

    indexMap = new HashMap<Long, HashMap<Long, ArrayList<Integer>>>();
    countMap = new HashMap<Long, HashMap<Long, Double>>();
    totalCountMap = new HashMap<Long, Double>();
    maxN = new HashMap<Long, HashMap<Long, Integer>>();
    minN = new HashMap<Long, HashMap<Long, Integer>>();

    for (int i = 0; i < roadDb.getSize(); i++) {
      GpsTrajectory gt = gpsDb.getTraj(i);
      Point srcPoint = gt.getPoint(0);
      Point destPoint = gt.getPoint(gt.getSize() - 1);
      SubCell srcCell = grid.pointInWhichSubCell(srcPoint);
      SubCell destCell = grid.pointInWhichSubCell(destPoint);
      int srcIndex = usedCellMap.get(srcCell);
      int destIndex = usedCellMap.get(destCell);
      Long cellKey = Util.calcKey(srcIndex, destIndex, usedCellSize);

      HashMap<Long, ArrayList<Integer>> currCellIndexMap = indexMap.get(cellKey);
      HashMap<Long, Integer> currMaxN = maxN.get(cellKey);
      HashMap<Long, Integer> currMinN = minN.get(cellKey);
      if (currCellIndexMap == null) {
        currCellIndexMap = new HashMap<Long, ArrayList<Integer>>();
        currMaxN = new HashMap<Long, Integer>();
        currMinN = new HashMap<Long, Integer>();
      }

      RoadTrajectory rt = roadDb.getTraj(i);
      Long roadSeqKey = Util.doubleHash(rt.getRoads(true), hashBase1, hashBase2);
      ArrayList<Integer> indexPtr = currCellIndexMap.get(roadSeqKey);
      if (indexPtr == null) {
        indexPtr = new ArrayList<Integer>();
        currMaxN.put(roadSeqKey, rt.getSize());
        currMinN.put(roadSeqKey, rt.getSize());
      } else {
        currMaxN.put(roadSeqKey, Math.max(rt.getSize(), currMaxN.get(roadSeqKey)));
        currMinN.put(roadSeqKey, Math.min(rt.getSize(), currMinN.get(roadSeqKey)));
      }
      indexPtr.add(i);
      currCellIndexMap.put(roadSeqKey, indexPtr);
      indexMap.put(cellKey, currCellIndexMap);
      maxN.put(cellKey, currMaxN);
      minN.put(cellKey, currMinN);
    }
    
    // calc count
    for (Long cellKey : indexMap.keySet()) {
      HashMap<Long, ArrayList<Integer>> currCellIndexMap = indexMap.get(cellKey);
      HashMap<Long, Double> currCountMap = new HashMap<Long, Double>();
      double total = 0.0;
      for (Long roadSeqKey : currCellIndexMap.keySet()) {
        double count = (double)currCellIndexMap.get(roadSeqKey).size();
        currCountMap.put(roadSeqKey, count);
        total += count;
      }
      countMap.put(cellKey, currCountMap);
      totalCountMap.put(cellKey, total);
    }

    // add noise
    if (privBudget > 0) {
      double eps = 1e-8;
      for (Long cellKey : countMap.keySet()) {
        HashMap<Long, Double> currCountMap = countMap.get(cellKey);
        double total = 0.0;
        for (Long roadSeqKey : currCountMap.keySet()) {
          double noiseFreeCount = currCountMap.get(roadSeqKey);
          LaplaceDistribution ld = new LaplaceDistribution(0, 1.0/privBudget);
          double noisyCount = noiseFreeCount + ld.sample();
          double count = Math.round(noisyCount);
          if (count <= 0.0) {
            count = eps;
          }
          currCountMap.put(roadSeqKey, count); // put the noisy value back in
          total += count;
        }
        countMap.put(cellKey, currCountMap);
        totalCountMap.put(cellKey, total);
      }
    }
  }

  // ~~use cpath install of opath, in order to speed up; add more~~
  // use opath (finally)
  public List<Integer> sample(SubCell srcCell, SubCell destCell) {
    List<Integer> seq = new ArrayList<Integer>();

    int srcIndex = usedCellMap.get(srcCell);
    int destIndex = usedCellMap.get(destCell);
    long key = Util.calcKey(srcIndex, destIndex, usedCellSize);

    Long hashcode = sampleForHashcode(key);
    List<Integer> candidateTrajs = indexMap.get(key).get(hashcode);
    RoadTrajectory r = roadDb.getTraj(candidateTrajs.get(0));

    List<Integer> uniqueRoads = r.getRoads(true);
    
    // add minn and maxn into List
    uniqueRoads.add(minN.get(key).get(hashcode));
    uniqueRoads.add(maxN.get(key).get(hashcode));

    return uniqueRoads;
  }

  public Long sampleForHashcode(Long cellKey) {
    HashMap<Long, Double> currCountMap = countMap.get(cellKey);
    double total = totalCountMap.get(cellKey);

    double randomVal = new Random().nextDouble();
    double totalSoFar = 0;
    for (Long h : currCountMap.keySet()) {
      double dist = currCountMap.get(h) / total;
      totalSoFar += dist;
      if (totalSoFar >= randomVal) {
        return h;
        // return indexMap.get(cellKey).get(h);
      }
    }
    return null;
  }
}
