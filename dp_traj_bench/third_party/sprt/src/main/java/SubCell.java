import java.math.RoundingMode;
import java.text.DecimalFormat;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;


public class SubCell {

	private double minX;
	private double maxX;
	private double minY;
	private double maxY;
  private int index_i;
  private int index_j;
  private Cell parent;

  public SubCell (double minx, double miny, 
          double xIncrement, double yIncrement, 
          int index_i, int index_j, Cell parent) {
		this.minX = minx;
		this.minY = miny;
		this.maxX = minx + xIncrement;
		this.maxY = miny + yIncrement;
    this.index_i = index_i;
    this.index_j = index_j;
    this.parent = parent;
	}

  public Cell getParent() {
    return this.parent;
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
	
	// samples and returns a random point in this cell 
	public Point sampleRandomPoint() {
    // just get center point
    		//double xcoord = (this.minX + this.maxX) / 2;
    		//double ycoord = (this.minY + this.maxY) / 2;
		// return new Point(xcoord, ycoord);

    // random sample
		double xcoord = this.minX + (new Random().nextDouble())*(this.maxX-this.minX);
		double ycoord = this.minY + (new Random().nextDouble())*(this.maxY-this.minY);
		// rounding to 5 digits after decimal place for producing more readable output
		DecimalFormat df = new DecimalFormat("#.########");
		df.setRoundingMode(RoundingMode.HALF_UP);
		xcoord = Double.parseDouble(df.format(xcoord));
		ycoord = Double.parseDouble(df.format(ycoord));
    // System.out.format("subcell size in Cell: %d\n", parent.getCellSize());
		return new Point(xcoord, ycoord);
	}
	
  public void debug() {
    System.out.format("key: <%d, %d>, parent: <%d, %d>(%d)\n", 
            index_i, index_j, parent.getIndexI(), parent.getIndexJ(),
            parent.getCellSize());
  }

}
