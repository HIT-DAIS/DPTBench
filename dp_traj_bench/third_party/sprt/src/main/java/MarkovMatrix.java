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

public class MarkovMatrix {
  public class MapWarpper {
    public Map<Integer, Double> value; // road => probs
    public MapWarpper() { value = new HashMap<Integer, Double>(); }
    public void add(int road, double val) {
      if (value.containsKey(road)) {
        value.put(road,  value.get(road) + val);
      } else {
        value.put(road, val);
      }
    }
    public void dddNoise(LaplaceDistribution ld, double eps) {
      for (Integer key : value.keySet()) {
        double src = value.get(key);
        if (src == 0.0) {
          continue;
        }
        double newval = src + ld.sample();
        if (newval > 0) {
          value.put(key, newval);
        } else {
          value.put(key, eps);
        }
      }
    }
    public double getValue(int road) {
      return value.get(road);
    }
    public double getValue(List<Integer> roadSeq) {
      double total = 0.0;
      int count = 0;
      for (int r : roadSeq) {
        Double v = value.get(r);
        if (v == null) {
          continue;
        }
        total += v;
        count += 1;
      }
      if (count > 1) {
        // System.out.format("more than 1 road in final matrix cell: %d\n", count);
      }
      return total;
    }
  }
  // amazing: https://www.zhihu.com/question/20928981
  private MapWarpper[][] matrix;

  private HashMap<Integer, HashSet<SubCell>> cellsInRoad;
  private ArrayList<SubCell> usedSubCellList;
  private HashMap<SubCell, Integer> cellIndexInOriMatrix;
  private HashMap<SubCell, HashSet<SubCell>> adjSubcells;

  // for get max n
  private HashMap<Long, Integer> maxnMap; // src&dest(cell) => maxn
  private HashMap<Long, Integer> miumMap; // src&dest(cell) => mium
  long maxRoad;
  long totalUsedCell;

  public MarkovMatrix(GlobalDatabase globalDB, Grid grid, double privBudget) {
    GpsTrajDatabase gpsDb = globalDB.getGpsTrajDatabase();
    RoadTrajDatabase opathDb = globalDB.getOpathDatabase();

    cellsInRoad = new HashMap<Integer, HashSet<SubCell>>();

    // get subcells contain gps points
    ArrayList<SubCellTrajectory> subCellTrajs = new ArrayList<SubCellTrajectory>();
    HashSet<SubCell> usedSubCellSet = new HashSet<SubCell>();
    for (int i = 0; i < gpsDb.getSize(); ++i) {
      SubCellTrajectory subCellTraj = new SubCellTrajectory(
              gpsDb.getTraj(i), grid, false);
      RoadTrajectory rt = opathDb.getTraj(i);

      for (int j = 0; j < subCellTraj.getSize(); ++j) {
        SubCell currSubCell = subCellTraj.getCell(j);

        int road = rt.getRoad(j);
        usedSubCellSet.add(currSubCell);
        HashSet<SubCell> ptr = cellsInRoad.get(road);
        if (ptr == null) {
          ptr = new HashSet<SubCell>();
        }
        ptr.add(currSubCell);
        cellsInRoad.put(road, ptr);
      }
      subCellTrajs.add(subCellTraj);
    }

    // init markovProbs
    usedSubCellList = new ArrayList<SubCell>();
    cellIndexInOriMatrix = new HashMap<SubCell, Integer>();
    for (SubCell c : usedSubCellSet) {
      cellIndexInOriMatrix.put(c, usedSubCellList.size());
      usedSubCellList.add(c);
    }
    totalUsedCell = usedSubCellList.size();
    System.out.format("totalUsedCell: %d\n", totalUsedCell);
    matrix = new MapWarpper[(int)totalUsedCell][(int)totalUsedCell];
    for (int i = 0; i < totalUsedCell; ++i) {
      for (int j = 0; j < totalUsedCell; ++j) {
        matrix[i][j] = new MapWarpper();
      }
    }

    // full markovProbs
    adjSubcells = new HashMap<SubCell, HashSet<SubCell>>();
    for (int i = 0; i < opathDb.getSize(); ++i) {
      RoadTrajectory roadTraj = opathDb.getTraj(i);
      SubCellTrajectory cellTraj = subCellTrajs.get(i);

      for (int j = 1; j < cellTraj.getSize(); ++j) {
        int currRoad = roadTraj.getRoad(j - 1);
        int nextRoad = roadTraj.getRoad(j);
        SubCell currCell = cellTraj.getCell(j - 1);
        SubCell nextCell = cellTraj.getCell(j);
        
        HashSet<SubCell> ptr = adjSubcells.get(currCell);
        if (ptr == null) {
          ptr = new HashSet<SubCell>();
        }
        ptr.add(nextCell);
        
        // DEBUG
        // if (next.getIndexI() != 0 && next.getIndexJ() != 0) {
          // System.out.format("it is ok\n");
        // }
        // END dof DEBUG

        adjSubcells.put(currCell, ptr);

        int currIdx = cellIndexInOriMatrix.get(currCell);
        int nextIdx = cellIndexInOriMatrix.get(nextCell);
        // System.out.format("currIdx: %d, nextIdx: %d\n", currIdx, nextIdx);
       
        matrix[currIdx][nextIdx].add(currRoad, 1.0 / (cellTraj.getSize()-1));
      }
    }

    // add noise to obtain noisyCounts
    double eps = 1e-6;
    if (privBudget > 0) {
      LaplaceDistribution ld = new LaplaceDistribution(0, 1.0/privBudget);
      for (int i = 0; i < totalUsedCell; ++i) {
        for (int j = 0; j < totalUsedCell; ++j) {
          matrix[i][j].dddNoise(ld, eps);
        }
      }
    }

    // do not normalize

    // calc maxnMap and miumMap
    maxRoad = opathDb.getMaxRoad(); 
    maxnMap = new HashMap<Long, Integer>();
    miumMap = new HashMap<Long, Integer>();
    for (SubCellTrajectory st : subCellTrajs) {
      SubCell srcCell = st.getCell(0);
      SubCell destCell = st.getCell(st.getSize() - 1);
      int srcCellIndex = cellIndexInOriMatrix.get(srcCell);
      int destCellIndex = cellIndexInOriMatrix.get(destCell);
      long key = Util.calcKey(srcCellIndex, destCellIndex, totalUsedCell);
      Integer maxn = maxnMap.get(key);
      Integer mium = miumMap.get(key);
      if (maxn == null) {
        maxnMap.put(key, st.getSize());
      } else {
        if (maxn < st.getSize()) {
          maxnMap.put(key, st.getSize());
        }
      }
      if (mium == null) {
        miumMap.put(key, st.getSize());
      } else {
        if (mium > st.getSize()) {
          miumMap.put(key, st.getSize());
        }
      }
    }
  }

  public HashMap<SubCell, HashSet<SubCell>> getAdjSubcells() {
    return this.adjSubcells;
  }

  public int getMaxTrajSize(SubCell srcCell, SubCell destCell) {
    int srcCellIndex = cellIndexInOriMatrix.get(srcCell);
    int destCellIndex = cellIndexInOriMatrix.get(destCell);
    long key = Util.calcKey(srcCellIndex, destCellIndex, totalUsedCell);
    return maxnMap.get(key);
  }

  public int getMinTrajSize(SubCell srcCell, SubCell destCell) {
    int srcCellIndex = cellIndexInOriMatrix.get(srcCell);
    int destCellIndex = cellIndexInOriMatrix.get(destCell);
    long key = Util.calcKey(srcCellIndex, destCellIndex, totalUsedCell);
    return miumMap.get(key);
  }

  public HashSet<SubCell> getCellsInRoad(int road) {
    return cellsInRoad.get(road);
  }
  public int getCellIndex(SubCell c) {
    return cellIndexInOriMatrix.get(c);
  }

  public double getValue(int x, int y, int road) {
    return this.matrix[x][y].getValue(road);
  }
  
  public double getValue(int x, int y, List<Integer> roadSeq) {
    return this.matrix[x][y].getValue(roadSeq);
  }
}
