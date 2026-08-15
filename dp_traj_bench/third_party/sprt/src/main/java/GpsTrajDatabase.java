import java.util.ArrayList;
import java.util.List;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;


public class GpsTrajDatabase {
  private List<GpsTrajectory> trajs;

  public GpsTrajDatabase(String filename) throws Exception {
    trajs = readGpsTrajFile(new File(filename));
  }

  public GpsTrajDatabase() {
    trajs = new ArrayList<GpsTrajectory>();
  }

  public void addTraj(GpsTrajectory traj) {
    this.trajs.add(traj);
  }

  public List<GpsTrajectory> readGpsTrajFile(File f) throws Exception {
		List<GpsTrajectory> tbR = new ArrayList<GpsTrajectory>();
		int trajCount = 0;
		BufferedReader br = new BufferedReader(new FileReader(f));
		String line = "";
		String cvsSplitBy = ";";
		while ((line = br.readLine()) != null) {
			if (line.startsWith("#")) {
				trajCount++;
			} else {
				line = line.substring(3); // first 3 chars: ">0:"
				String[] coordPairs = line.split(cvsSplitBy);  // coordPair: x,y
				GpsTrajectory newTraj = new GpsTrajectory();
				for (String s : coordPairs) {
					String[] twocoords = s.split(",");
					double xCoord = Double.parseDouble(twocoords[0]);
					double yCoord = Double.parseDouble(twocoords[1]);
					newTraj.addCoordinates(xCoord, yCoord);					
				}
        if (newTraj.getSize() == 0) {
				  System.out.println("[readGpsTrajFile] Empty Line");
        }
				tbR.add(newTraj);
			}
		}
		br.close();
		System.out.println("Read " + tbR.size() + " Gps trajectories from file.");
		return tbR;
	}
	
  public List<GpsTrajectory> getTrajs() {
    return this.trajs;
  }

  public int getSize() {
    return this.trajs.size();
  }

  public GpsTrajectory getTraj(int index) {
    return this.trajs.get(index);
  }

}
