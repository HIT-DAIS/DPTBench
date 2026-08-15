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

public class GlobalDatabase {
  private GpsTrajDatabase gpsDb;
  private RoadTrajDatabase opathDb;
  private RoadTrajDatabase cpathDb;
  private RoadGeometry roadGeometry;

  public GlobalDatabase(String gpsTrajFile, String opathTrajFile, 
          String cpathTrajFile, String roadGeometryFile) throws Exception {
    roadGeometry = new RoadGeometry(roadGeometryFile);
    GpsTrajDatabase gpsTrajDbTemp = new GpsTrajDatabase(gpsTrajFile); 

    long maxRoad = roadGeometry.getSize();
    RoadTrajDatabase cpathTrajDbTemp = new RoadTrajDatabase(cpathTrajFile, maxRoad);
    RoadTrajDatabase opathTrajDbTemp = new RoadTrajDatabase(opathTrajFile, maxRoad);

    gpsDb = new GpsTrajDatabase();
    opathDb = new RoadTrajDatabase(maxRoad);
    cpathDb = new RoadTrajDatabase(maxRoad);

    for (int i = 0; i < cpathTrajDbTemp.getSize(); i++) {
      if (cpathTrajDbTemp.getTraj(i).isEmpty()) {
        continue;
      }

      gpsDb.addTraj(gpsTrajDbTemp.getTraj(i));
      opathDb.addTraj(opathTrajDbTemp.getTraj(i));
      cpathDb.addTraj(cpathTrajDbTemp.getTraj(i));
    }
  } 

  public GpsTrajDatabase getGpsTrajDatabase() {
    return this.gpsDb;
  }

  public RoadTrajDatabase getOpathDatabase() {
    return this.opathDb;
  }

  public RoadTrajDatabase getCpathDatabase() {
    return this.cpathDb;
  }

  public RoadGeometry getRoadGeometry() {
    return this.roadGeometry;
  }

  /*
  public int sampleNForCertainRoadTrajectory(List<Integer> roads, double privBudget) {
    HashMap<Integer, Integer> currN = opathDb.getCartesianProductRoad(roads);

    // add noise
    if (privBudget > 0) {
      // no noise if privBudget <= 0
      for (int len : currN.keySet()) {
        int noiseFreeCount = currN.get(len);
        LaplaceDistribution ld = new LaplaceDistribution(0, 1.0/privBudget);
        double noisyCount = noiseFreeCount + ld.sample();
        if (noisyCount < 0) {
          noisyCount = 0;
        }
        int count = (int) Math.round(noisyCount);
        currN.put(len, count); // put the noisy value back in
      }
    }
    
    // sample N (with sxy idea)
    int total = 0, ans = -1;
    for (Map.Entry<Integer, Integer> e : currN.entrySet()) {
      total += e.getValue();
    }
    double randomVal = new Random().nextDouble();
    double totalSoFar = 0;
    for (Map.Entry<Integer, Integer> e : currN.entrySet()) {
      int len = e.getKey();
      int count = e.getValue();
      double dist = 1.0 * count / total;
      totalSoFar += dist;
      if (totalSoFar >= randomVal) {
        ans = len;
        break;
      }
    }
    return ans;
  }
  */

}
