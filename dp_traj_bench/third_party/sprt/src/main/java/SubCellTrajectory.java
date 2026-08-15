import java.util.ArrayList;
import java.util.List;


public class SubCellTrajectory {
	
  private List<SubCell> trajCells;

  public SubCellTrajectory (GpsTrajectory gt, Grid grid, boolean unique) {
    trajCells = new ArrayList<SubCell>();
    SubCell preCell = null;
    for (int i = 0; i < gt.getSize(); ++i) {
      Point p = gt.getPoint(i);
      SubCell currSubCell = grid.pointInWhichSubCell(p);
      if (preCell == currSubCell) {
        if (unique) {
          continue;
        }
      } else {
        preCell = currSubCell;
      }
      trajCells.add(currSubCell);
    }
  }
	
	public SubCellTrajectory (SubCell[] cellerino) {
		trajCells = new ArrayList<SubCell>();
		for (SubCell s : cellerino) 
			trajCells.add(s);
	}

  public SubCellTrajectory (List<SubCell> cellerino) {
		trajCells = cellerino;
	}

	public List<SubCell> getCells() {
		return this.trajCells;
	}

  public int getSize() {
    return this.trajCells.size();
  }

  public SubCell getCell(int idx) {
    return this.trajCells.get(idx);
  }
}
