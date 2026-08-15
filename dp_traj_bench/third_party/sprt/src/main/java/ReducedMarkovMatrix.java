import java.util.ArrayList;
import java.util.Random;
import java.util.Map;
import java.util.List;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Queue;
import java.util.LinkedList;


import org.apache.commons.math3.distribution.LaplaceDistribution;

public class ReducedMarkovMatrix {
  private double[][] markovMatrix;

  // new matrix
  private ArrayList<SubCell> newUsedSubCells;
  private HashMap<SubCell, Integer> cellIndexInNewMatrix;
  private HashMap<SubCell, HashSet<SubCell>> adjSubcellsInNewMatrix;

  int usedSubCellCount;

  public int getSize() {
    return usedSubCellCount;
  }

  public double[][] getMatrix() {
    return this.markovMatrix;
  }

  public ReducedMarkovMatrix(
          MarkovMatrix matrix, List<Integer> roadSeq,
          SubCell srcCell, SubCell destCell) {
    adjSubcellsInNewMatrix = new HashMap<SubCell, HashSet<SubCell>>();
    newUsedSubCells = new ArrayList<SubCell>();
    cellIndexInNewMatrix = new HashMap<SubCell, Integer>();

    // => gen reduced matrix (step one)
    // get subcells in uesd road sequence
    ArrayList<SubCell> newUsedSubCellsOne = new ArrayList<SubCell>();
    HashMap<SubCell, Integer> cellIndexInNewMatrixOne = new HashMap<SubCell, Integer>();
    for (int road : roadSeq) {
      HashSet<SubCell> cellsInCurrRoad = matrix.getCellsInRoad(road);
      if (cellsInCurrRoad == null) {
        // use cpath (road may not exist)
        continue;
      }
      for (SubCell c : cellsInCurrRoad) {
        if (cellIndexInNewMatrixOne.containsKey(c)) {
          // System.out.println("cell already exist, skip");
          continue;
        }
        cellIndexInNewMatrixOne.put(c, newUsedSubCellsOne.size());
        newUsedSubCellsOne.add(c);
      }
    }
    // System.out.format("cellIndexInNewMatrix(Step1) size: %d\n", cellIndexInNewMatrixOne.size());
    // init new markov matrix
    int usedSubCellCountOne = newUsedSubCellsOne.size();
    double[][] markovMatrixOne = new double[usedSubCellCountOne][usedSubCellCountOne];
    for (int i = 0; i < usedSubCellCountOne; ++i) {
      for (int j = 0; j < usedSubCellCountOne; ++j) {
        SubCell curr = newUsedSubCellsOne.get(i);
        SubCell next = newUsedSubCellsOne.get(j);
        int currIdxInOriMatrix = matrix.getCellIndex(curr);
        int nextIdxInOriMatrix = matrix.getCellIndex(next);
        markovMatrixOne[i][j] = matrix.getValue(
                currIdxInOriMatrix, nextIdxInOriMatrix, roadSeq);
      }
    }

    // => gen smaller matrix (step two)
    ArrayList<Integer> smallerUsedCellIndexes = getSmallerUsedCellIndexes(
            markovMatrixOne, cellIndexInNewMatrixOne.get(srcCell), cellIndexInNewMatrixOne.get(destCell));
    for (int index : smallerUsedCellIndexes) {
      SubCell c = newUsedSubCellsOne.get(index);
      cellIndexInNewMatrix.put(c, newUsedSubCells.size());
      newUsedSubCells.add(c);
    } 

    usedSubCellCount = smallerUsedCellIndexes.size();
    markovMatrix = new double[usedSubCellCount][usedSubCellCount];
    for (int i = 0; i < usedSubCellCount; ++i) {
      for (int j = 0; j < usedSubCellCount; ++j) {
        SubCell curr = newUsedSubCells.get(i);
        SubCell next = newUsedSubCells.get(j);
        int currIdxInOriMatrix = matrix.getCellIndex(curr);
        int nextIdxInOriMatrix = matrix.getCellIndex(next);
        markovMatrix[i][j] = matrix.getValue(
                currIdxInOriMatrix, nextIdxInOriMatrix, roadSeq);
      }
    }
    // System.out.format("cellIndexInNewMatrix(Step2) size: %d\n", cellIndexInNewMatrix.size());

    // normalize
    for (int i = 0; i < usedSubCellCount; ++i) {
      double sumOfRow = 0.0;
      for (int j = 0; j < usedSubCellCount; ++j) {
        sumOfRow += markovMatrix[i][j];
      }
      if (sumOfRow == 0.0) {
        for (int j = 0; j < usedSubCellCount; ++j) {
          markovMatrix[i][j] = 0.0;
        }
      } else {
        for (int j = 0; j < usedSubCellCount; ++j) {
          markovMatrix[i][j] /= sumOfRow;
        }
      }
    }

    HashMap<SubCell, HashSet<SubCell>> adjSubcells = matrix.getAdjSubcells();
    for (SubCell currCell : adjSubcells.keySet()) {
      HashSet<SubCell> nextCells = adjSubcells.get(currCell);
      HashSet<SubCell> newNextCells = new HashSet<SubCell>();
      for (SubCell c : newUsedSubCells) {
        if (nextCells.contains(c)) {
          newNextCells.add(c);
        }
      }
      adjSubcellsInNewMatrix.put(currCell, newNextCells);
    }

  }

  public ArrayList<Integer> getSmallerUsedCellIndexes(
            double[][] markovMatrixOne, int src, int dest) {
    ArrayList<Integer> smallerUsedCells = new ArrayList<Integer>();
    int total = markovMatrixOne.length;
    boolean[] srcReached = new boolean[total];
    boolean[] canReachDest = new boolean[total];

    Queue<Integer> queue = new LinkedList<Integer>();
    srcReached[src] = true;
    queue.offer(src);
    while (queue.isEmpty() == false) {
      int curr = queue.poll();
      for (int i = 0; i < total; ++i) {
        if (srcReached[i] == false && markovMatrixOne[curr][i] > 0.0) {
          srcReached[i] = true;
          queue.offer(i);
        }
      }
    }
    canReachDest[dest] = true;
    queue.offer(dest);
    while (queue.isEmpty() == false) {
      int curr = queue.poll();
      for (int i = 0; i < total; ++i) {
        if (canReachDest[i] == false && markovMatrixOne[i][curr] > 0.0) {
          canReachDest[i] = true;
          queue.offer(i);
        }
      }
    }
    for (int i = 0; i < total; ++i) {
      if (srcReached[i] && canReachDest[i]) {
        smallerUsedCells.add(i);
      }
    }

    return smallerUsedCells;
  }

  public HashSet<SubCell> getAdjSubcells(SubCell c) {
    // adj subcell may not in road traj.
    if (c == null) {
      System.out.println("getAdjSubcells SubCell c == null");
    }
    // c.debug();
    return this.adjSubcellsInNewMatrix.get(c);
  }

  public int getPosInMatrix(SubCell c) {
    if (c == null) {
      System.out.println("getPosInMatrix SubCell c == null");
    }
    // c.debug();
    // System.out.format("index: %d\n", cellIndexInNewMatrix.get(c));
    
    Integer index = this.cellIndexInNewMatrix.get(c);
    if (index == null) {
      return -1;
    } else {
      return index;
    }
  }
}
