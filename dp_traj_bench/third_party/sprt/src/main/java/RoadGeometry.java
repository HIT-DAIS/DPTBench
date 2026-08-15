import java.util.List;
import java.util.ArrayList;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

public class RoadGeometry {
  private List<GpsTrajectory> trajs;

  public RoadGeometry(String filename) throws Exception {
    readGeometryFile(new File(filename));
  }

  public void readGeometryFile(File f) throws Exception {
    trajs = new ArrayList<GpsTrajectory>();
		int trajCount = 0;
		BufferedReader br = new BufferedReader(new FileReader(f));
		String line = null;
		String cvsSplitBy = ",";
		while ((line = br.readLine()) != null) {
			line = line.substring(12, line.length() - 1); // first 3 chars: "LINESTRING (", end 1 chars: ")"
			String[] coordPairs = line.split(cvsSplitBy);  // coordPair: x,y
      GpsTrajectory road = new GpsTrajectory();
      for (String s : coordPairs) {
        s = s.trim();
				String[] twocoords = s.split(" ");
				double xCoord = Double.parseDouble(twocoords[0]);
				double yCoord = Double.parseDouble(twocoords[1]);
				road.addCoordinates(xCoord, yCoord);					
			}
      trajCount += 1;
      trajs.add(road);
		}
		
		br.close();
		System.out.println("Read " + trajCount + " GpsRoad trajectories from file.");
	}

  public int getSize() {
    return this.trajs.size();
  }

  public GpsTrajectory getGeometry(int index) {
    return this.trajs.get(index);
  }

};
