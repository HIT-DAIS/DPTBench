import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;


public class GridRoadTrajectory {
	
  private RoadTrajectory roads;
  private List<GridTrajectory> trajs;
  private HashMap<Integer, GridTrajectory> roadToGpsTrajectory;
	
	public GridRoadTrajectory(RoadTrajectory t, RoadGeometry roadGeometry, Grid g, boolean unique) {
    roads = t;
    trajs = new ArrayList<GridTrajectory>();
    int preRoad = -1;
    roadToGpsTrajectory = new HashMap<Integer, GridTrajectory>();
    for (int i = 0; i < t.getSize(); ++i) {
      int r = t.getRoad(i);
      if (r != preRoad) {
        GpsTrajectory gt = roadGeometry.getGeometry(r);
        // interpWanted = true
        GridTrajectory gridTraj = new GridTrajectory(gt, g, true);
        trajs.add(gridTraj);
        roadToGpsTrajectory.put(r, gridTraj);
        preRoad = r;
      } else {
        if (unique) {
          continue;
        } else {
          GpsTrajectory gt = roadGeometry.getGeometry(r);
          // interpWanted = true
          GridTrajectory gridTraj = new GridTrajectory(gt, g, true);
          trajs.add(gridTraj);
        }
      }

    }
	}
	
  public RoadTrajectory getRoads() {
    return roads;
  }

  public GridTrajectory getGridTraj(int road) {
    return roadToGpsTrajectory.get(road);
  }

  public List<GridTrajectory> getGridTrajs() {
    return trajs;
  }
};
