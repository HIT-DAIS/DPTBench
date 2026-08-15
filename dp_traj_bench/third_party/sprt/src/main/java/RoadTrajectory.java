import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.HashSet;


public class RoadTrajectory {
	
	private List<Integer> roads;
  private Set<Integer> uniqueRoads;
  private int maxRoad;
	
	public RoadTrajectory() {
		this.roads = new ArrayList<Integer>();
    this.uniqueRoads = new HashSet<Integer>();
    this.maxRoad = -1;
	}
	
	public RoadTrajectory(List<Integer> x) {
		this.roads = new ArrayList<Integer>();
    this.uniqueRoads = new HashSet<Integer>();
    this.maxRoad = -1;
		for (int i = 0; i < x.size(); i++) {
			this.roads.add(x.get(i));
      this.uniqueRoads.add(x.get(i));
      if (this.maxRoad < x.get(i)) {
        this.maxRoad = x.get(i);
      }
		}
	}
	
  public List<Integer> getRoads(boolean unique) {
    if (unique) {
      List<Integer> uniqueRoads = new ArrayList<Integer>();
      int pre = -1;
      for (int r : roads) {
        if (pre == r) {
          continue;
        }
        pre = r;
        uniqueRoads.add(r);
      }
      return uniqueRoads;
    } else {
      return roads;
    }
  }
	
  public int getMaxRoad() {
    return this.maxRoad;
  }

	public void addRoad(int x) {
    this.roads.add(x);
    this.uniqueRoads.add(x);
    if (this.maxRoad < x) {
      this.maxRoad = x;
    }
	}
	
  public boolean isEmpty() {
    return getSize() == 0;
  }

	public int getSize() {
		return roads.size();
	}

  public Set<Integer> getUniqueRoads() {
    return uniqueRoads;
  }
	
	public String getRoadString(int pos) {
		return this.roads.get(pos).toString();
	}
	
	public int getRoad(int pos) {
		return this.roads.get(pos);
	}

  //Getter and Setters
  // to String
  @Override
  public boolean equals(Object o) {
      if (this == o) return true;
      if (o == null || getClass() != o.getClass()) return false;
      RoadTrajectory rt = (RoadTrajectory) o;
      for (int i = 0; i < roads.size(); i++) {
        if (roads.get(i) != rt.roads.get(i)) {
          return false;
        }
      }
      return true;
  }

  @Override
  public int hashCode() {
    int result = 0;
    for (int i = 0; i < roads.size(); i++) {
      result = 31 * result + (int)roads.get(i);
    }
    return result;
  }
}
