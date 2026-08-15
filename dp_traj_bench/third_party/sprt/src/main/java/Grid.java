import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;


public class Grid {
	
	Cell[][] cells; // NxN matrix of cells
  List<Cell> listCells;

  int gridSize;
  double minX, maxX;
  double minY, maxY;
  double xIncrement, yIncrement;
	
	public Grid (int gridSize, double minX, double maxX, double minY, double maxY) {
		// initialize 
    this.minX = minX;
    this.maxX = maxX;
    this.minY = minY;
    this.maxY = maxY;
    this.gridSize = gridSize;
		cells = new Cell[gridSize][gridSize];
		
		// fill with cells
		xIncrement = (maxX-minX) / ((double) gridSize);
		yIncrement = (maxY-minY) / ((double) gridSize);
    // System.out.format("Grid - xIncrement: %f, yIncrement: %f\n",xIncrement, yIncrement);
		for (int i = 0; i < gridSize; i++) {
			for (int j = 0; j < gridSize; j++) {
				cells[i][j] = new Cell(minX+xIncrement*i, minY+yIncrement*j,
						xIncrement, yIncrement, i, j);
			}
		}

    listCells = new ArrayList<Cell>();
    for (int i = 0; i < gridSize; i++) {
      for (int j = 0; j < gridSize; j++) {
        listCells.add(cells[i][j]);
      }
    }
	}
	
	public List<Cell> getCells() {
		return listCells;
	}
	
	public int getPosInListForm(Cell c1) {
    int index_i = c1.getIndexI();
    int index_j = c1.getIndexJ();
    return index_i * gridSize + index_j;
	}
	
	public Cell[][] getCellMatrix() {
		return cells;
	}
	
	public boolean areAdjacent (Cell c1, Cell c2) {
		int c1x = c1.getIndexI();
    int c1y = c1.getIndexJ();
    int c2x = c2.getIndexI();
    int c2y = c2.getIndexJ();

    int[] dx = {1, -1, 0, 0, 1, 1, -1, -1};
    int[] dy = {0, 0, 1, -1, 1, -1, 1, -1};

    for (int i = 0; i < 8; i++) {
      if (c1x + dx[i] == c2x && c1y + dy[i] == c2y) {
        return true;
      }
    }

    return false;
	}
	
	public List<Cell> getAdjacentCells (Cell c1) {
		List<Cell> tbr = new ArrayList<Cell>();
		for (int i = 0; i < listCells.size(); i++) {
			if (this.areAdjacent(listCells.get(i), c1))
				tbr.add(listCells.get(i));
		}
		return tbr;
	}
	
	// return the list of cells on the shortest path between start cell and end cell
	public List<Cell> giveInterpolatedRoute (Cell start, Cell end) {
		// locate cells
		int startx = -1, starty = -1, endx = -1, endy = -1;
		boolean startfound = false, endfound = false;
		for (int i = 0; i < gridSize; i++) {
			for (int j = 0; j < gridSize; j++) {
				if (start == cells[i][j]) {
					startx = i;
					starty = j;
					startfound = true;
				}
				if (end == cells[i][j]) {
					endx = i;
					endy = j;
					endfound = true;
				}
			}
		}
		if (startfound == false || endfound == false) {
			System.out.println("cells not found, cannot interpolate");
			return null;
		}
		// compute shortest path between them 
		List<Cell> tbr = new ArrayList<Cell>();
		int currx = startx;
		int curry = starty;
		while (true) {
			tbr.add(this.cells[currx][curry]); // adds startcell, never the endcell
			if (endx > currx) {
				currx = currx+1;
			} else if (endx < currx) {
				currx = currx-1;
			} else {
				currx = currx;
			}
			if (endy > curry) {
				curry = curry + 1;
			} else if (endy < curry) {
				curry = curry - 1;
			} else {
				curry = curry;
			}
			
			if (currx == endx && curry == endy) 
				break;
		}
		return tbr;
	}
	
	public int findShortestLengthBetween (Cell start, Cell end) {
		List<Cell> shortestPath = this.giveInterpolatedRoute(start, end);
		shortestPath.add(end); // because giveInterpolatedRoute doesnt add end cell
		return shortestPath.size();
	}

  public void divideFurther(GpsTrajDatabase gpsDb, double gridConstant) {

		// calculate actual densities (in cell with point)
    HashMap<Cell, Double>cellDensities = new HashMap<Cell, Double>();
    for (Cell c : this.getCells()) {
      cellDensities.put(c, 0.0);
    }

    for (int i = 0; i < gpsDb.getSize(); i++) {
      GpsTrajectory t = gpsDb.getTraj(i);
      int size = t.getSize();
      for (int j = 0; j < size; ++j) {
        Point p = t.getPoint(j);
        Cell c = pointInWhichCell(p);
        cellDensities.put(c, cellDensities.get(c) + 1.0);
      }
    }
    
		// do not add noise to densities

		// => divide into further cells
		for (Cell c : this.getCells()) { 
      c.divideFurtherIntoSubCells(cellDensities.get(c), gridConstant); 
		}
	}
	
  public Cell pointInWhichCell(Point p) {
    // determin point in which cell
    double x = p.getX();
    double y = p.getY();
    // 1e-8
    int idxX = (int)((x - minX) / xIncrement + 1e-8); // floor
    int idxY = (int)((y - minY) / yIncrement + 1e-8); // floor
    // System.out.format("gridSize: %d, idxX: %d, idxY: %d\n", gridSize, idxX, idxY);
    // System.out.format("maxY: %f, y: %f, idxY: %f\n", maxY, y, (y - minY) / yIncrement);
    Cell cell = cells[idxX][idxY];

    return cell;
  } 

  public SubCell pointInWhichSubCell(Point p) {
    Cell cell = pointInWhichCell(p);

    return cell.pointInWhichSubCell(p);
  }
}
