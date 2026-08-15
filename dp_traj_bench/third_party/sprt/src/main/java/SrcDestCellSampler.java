import java.util.ArrayList;
import java.util.Random;
import java.util.Map;
import java.util.List;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.util.HashMap;
import java.util.HashSet;

import org.apache.commons.math3.distribution.LaplaceDistribution;

public class SrcDestCellSampler {
  // for smaple src&dest cell
  private HashMap<Long, Double> cellCountMap; // src&dest(cell) => count
  private double totalCount;

  private ArrayList<SubCell> usedCellList;
  private HashMap<SubCell, Integer> usedCellMap; // cell => index in usedCellList
  private long usedCellSize; // for hash

  public ArrayList<SubCell> getUsedCellList() {
    return usedCellList;
  }

  public HashMap<SubCell, Integer> getUsedCellMap() {
    return usedCellMap;
  }

  public SrcDestCellSampler(GpsTrajDatabase gpsDb, Grid grid, double privBudget) {
    cellCountMap = new HashMap<Long, Double>();
    usedCellList = new ArrayList<SubCell>();
    usedCellMap = new HashMap<SubCell, Integer>();

    // get usedCellSize
    for (int i = 0; i < gpsDb.getSize(); ++i) {
      GpsTrajectory gt = gpsDb.getTraj(i);
      Point srcPoint = gt.getPoint(0);
      Point destPoint = gt.getPoint(gt.getSize() - 1);

      SubCell srcCell = grid.pointInWhichSubCell(srcPoint);
      SubCell destCell = grid.pointInWhichSubCell(destPoint);

      Integer index = null;
      index = usedCellMap.get(srcCell);
      if (index == null) {
        index = usedCellList.size();
        usedCellMap.put(srcCell, index);
        usedCellList.add(srcCell);
      }

      index = usedCellMap.get(destCell);
      if (index == null) {
        index = usedCellList.size();
        usedCellMap.put(destCell, index);
        usedCellList.add(destCell);
      }
    }
    usedCellSize = usedCellList.size();

    totalCount = 0.0;
    for (int i = 0; i < gpsDb.getSize(); i++) {
      GpsTrajectory gt = gpsDb.getTraj(i);
      Point srcPoint = gt.getPoint(0);
      Point destPoint = gt.getPoint(gt.getSize() - 1);

      SubCell srcCell = grid.pointInWhichSubCell(srcPoint);
      SubCell destCell = grid.pointInWhichSubCell(destPoint);

      int srcCellIndex = usedCellMap.get(srcCell);
      int destCellIndex = usedCellMap.get(destCell);

      Long key = Util.calcKey(srcCellIndex, destCellIndex, usedCellSize);

      if (cellCountMap.containsKey(key)) {
        cellCountMap.put(key, cellCountMap.get(key) + 1.0);
      } else {
        cellCountMap.put(key, 1.0);
      }

      totalCount += 1.0;
    }

    // add noise
    if (privBudget > 0) {
      totalCount = 0.0;
      double eps = 1e-8;
      for (Long key : cellCountMap.keySet()) {
        double noiseFreeCount = cellCountMap.get(key);
        LaplaceDistribution ld = new LaplaceDistribution(0, 1.0 / privBudget);
        double noisyCount = noiseFreeCount + ld.sample();
        double count = Math.round(noisyCount);
        if (count <= 0.0) {
          count = eps;
        }
        cellCountMap.put(key, count); // put the noisy value back in
        totalCount += count;
      }
    }
  }

  public SubCell[] sample() {
    SubCell[] tbr = new SubCell[2];

    double randomVal = new Random().nextDouble();
    double totalSoFar = 0;
    for (long key : cellCountMap.keySet()) {
      double count = cellCountMap.get(key);
      double dist = 1.0 * count / totalCount;
      totalSoFar += dist;
      if (totalSoFar >= randomVal) {
        int destCellIndex = (int)(key % usedCellSize);
        int srcCellIndex = (int)(key / usedCellSize);
        tbr[0] = usedCellList.get(srcCellIndex);
        tbr[1] = usedCellList.get(destCellIndex);
        return tbr;
      }
    }
    System.out.println("Error: Failed to sampleSubCellFromRoad");
    return null;
  }
}
