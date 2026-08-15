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


public class RoadTrajDatabase {
  private List<RoadTrajectory> trajs;
  
  private long maxRoad;

  public RoadTrajDatabase(String filename, long maxRoad) throws Exception {
    trajs = readRoadTrajFile(new File(filename));
    this.maxRoad = maxRoad;
  }
	
  public RoadTrajDatabase(long maxRoad) {
    trajs = new ArrayList<RoadTrajectory>();
    this.maxRoad = maxRoad;
  }

  public void addTraj(RoadTrajectory traj) {
    this.trajs.add(traj);
  }

  public long getMaxRoad() {
    return this.maxRoad;
  }

  private List<RoadTrajectory> readRoadTrajFile(File f) throws Exception {
    List<RoadTrajectory> tbR = new ArrayList<RoadTrajectory>();
    int trajCount = 0;
    BufferedReader br = new BufferedReader(new FileReader(f));
    String line = null;
		String cvsSplitBy = ",";
    while ((line = br.readLine()) != null) {
        RoadTrajectory newTraj = new RoadTrajectory();
        trajCount++;
        if (line.equals("")) {
          // System.out.println("ok");
        } else {
          String[] roads = line.split(cvsSplitBy);
          for (String s : roads) {
            int road = Integer.parseInt(s);
            newTraj.addRoad(road);
          }
        }
			  tbR.add(newTraj);
    }
    br.close();
    System.out.println("Read " + tbR.size() + " Road trajectories from file.");
    return tbR; 
  }

  public int getSize() {
    return this.trajs.size();
  }

  public RoadTrajectory getTraj(int index) {
    return this.trajs.get(index);
  }

  /*
  public HashMap<Integer, HashMap<Integer, Integer>> getNInEachRoad() {
    // only for opath
    nInEachRoad = new HashMap<Integer, HashMap<Integer, Integer>>();
    
    int preRoad = -1;
    int n = 0;
    for (RoadTrajectory rt : trajs) {
      for (int i = 0; i < rt.getSize(); ++i) {
        int r = rt.getRoad(i);
        if (preRoad == -1) {
          preRoad = r;
          n = 0;
        }
        if (preRoad == r) {
          n += 1;
        } else {
          if (nInEachRoad.containsKey(preRoad) == false) {
            nInEachRoad.put(preRoad, new HashMap<Integer, Integer>());
          }

          HashMap<Integer, Integer> ptr = nInEachRoad.get(preRoad);
          if (ptr.containsKey(n) == false) {
            ptr.put(n, 0);
          }
          ptr.put(n, ptr.get(n) + 1);
          
          preRoad = r;
          n = 1;
        }
      }
    }
    if (nInEachRoad.containsKey(preRoad) == false) {
      nInEachRoad.put(preRoad, new HashMap<Integer, Integer>());
    }
    HashMap<Integer, Integer> ptr = nInEachRoad.get(preRoad);
    if (ptr.containsKey(n) == false) {
      ptr.put(n, 0);
    }
    ptr.put(n, ptr.get(n) + 1);

    return nInEachRoad;
  }

  public HashMap<Integer, Integer> getCartesianProductRoad(List<Integer> roads) {
    if (nInEachRoad == null) {
      getNInEachRoad();
    }
    // cartesian product
    HashMap<Integer, Integer> currN = new HashMap<Integer, Integer>();
    currN.put(0, 1); // n = 0, count = 1
    for (int road : roads) {
      // System.out.format("curr road: %d\n", road);
      HashMap<Integer, Integer> roadN = nInEachRoad.get(road);
      if (roadN == null) {
        System.out.println("null !");
      }
      HashMap<Integer, Integer> nextN = new HashMap<Integer, Integer>();
      for (Map.Entry<Integer, Integer> currE : currN.entrySet()) {
        for (Map.Entry<Integer, Integer> roadE : roadN.entrySet()) {
          int new_len = currE.getKey() + roadE.getKey();
          int new_count = currE.getValue() + roadE.getValue();
          if (nextN.containsKey(new_len) == false) {
            nextN.put(new_len, 0);
          }
          nextN.put(new_len, nextN.get(new_len) + new_count);
        }
      }
      currN = nextN;
    }
    return currN;
  }
  */
}
