import java.math.RoundingMode;
import java.text.DecimalFormat;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;


public class Cell {
	
	private double minX;
	private double maxX;
	private double minY;
	private double maxY;
  private double xIncrement;
  private double yIncrement;
  private int index_i;
  private int index_j;
  private int cellSize;
  private SubCell[][] subCells;
	
	public Cell (double minx, double miny, double xIncrement, double yIncrement, int index_i, int index_j) {
		this.minX = minx;
		this.minY = miny;
		this.maxX = minx + xIncrement;
		this.maxY = miny + yIncrement;
    this.xIncrement = xIncrement;
    this.yIncrement = yIncrement;
    this.index_i = index_i;
    this.index_j = index_j;
	}
 
  public int getCellSize() {
    return cellSize;
  }

  public int getIndexI() {
    return this.index_i;
  }

  public int getIndexJ() {
    return this.index_j;
  }
	
	public boolean inCell(double xCoord, double yCoord) {
		if (xCoord >= this.minX && xCoord <= this.maxX && yCoord >= this.minY && yCoord <= this.maxY)
			return true;
		else
			return false;
	}
	
	public boolean inCell(Point p) {
		double xcoord = p.getX();
		double ycoord = p.getY();
		return inCell(xcoord, ycoord);
	}
	
  public void divideFurtherIntoSubCells(double cellDensitie, double beta) {
    cellSize = (int)Math.ceil(Math.sqrt(cellDensitie / beta));
    System.out.format("cellSize: %d (cellDensitie: %f)\n", cellSize, cellDensitie);
    if (cellSize <= 0) {
      cellSize = 1;
    }

    // initialize
    subCells = new SubCell[cellSize][cellSize];

    // fill with subcells
    double xIncrement = (this.maxX-this.minX)/((double)cellSize);
    double yIncrement = (this.maxY-this.minY)/((double)cellSize);

    for (int i = 0; i < cellSize; i++) {
      for (int j = 0; j < cellSize; j++) {
        subCells[i][j] = new SubCell(this.minX + xIncrement * i,
                this.minY + yIncrement * j, xIncrement, yIncrement,
                i, j, this);
      }
    }
  }

  public SubCell pointInWhichSubCell(Point p) {
    double x = p.getX();
    double y = p.getY();
    double subcellXIncrement = (this.maxX-this.minX)/((double)cellSize);
    double subcellYIncrement = (this.maxY-this.minY)/((double)cellSize);
    int idxX = (int)((x - minX) / subcellXIncrement); // floor
    int idxY = (int)((y - minY) / subcellYIncrement); // floor
    
    // if (idxX != 0 && idxY != 0) {
      // System.out.format("<<%d, %d>>\n", idxX, idxY);
    // }
    return subCells[idxX][idxY];
  }

  public String getName() {
    return String.valueOf(index_i) + "," + String.valueOf(index_j);
  }
}
