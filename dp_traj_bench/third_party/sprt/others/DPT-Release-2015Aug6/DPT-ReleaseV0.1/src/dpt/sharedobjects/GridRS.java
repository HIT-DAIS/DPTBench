package dpt.sharedobjects;

import java.util.ArrayList;
import dpt.sharedobjects.tracedb.raw.RawLocation;
import dpt.sharedobjects.tracedb.rs.RSLocation;

public class GridRS extends RS{

	private double minX,maxX;  
	private double minY,maxY;
	private double intX,intY; //grid cell size intX x intY
	private int dimX, dimY; //dimension of grid
	//boolean[][] validLocations;
	private Neighbor[][] neighbors;
	
	
	public GridRS(int rsId, double minX, double maxX, double minY, double maxY,
			double intX, double intY) {
		super(rsId);
		this.minX = minX;
		this.maxX = maxX;
		this.minY = minY;
		this.maxY = maxY;
		this.intX = intX;
		this.intY = intY;
		this.dimX = (int)((maxX-minX)/intX+1);
		this.dimY = (int)((maxY-minY)/intY+1);
		this.neighbors =  new Neighbor[dimX][dimY];
	}
		
	
	public double getMinX() {
		return minX;
	}

	public void setMinX(double minX) {
		this.minX = minX;
	}

	public double getMaxX() {
		return maxX;
	}

	public void setMaxX(double maxX) {
		this.maxX = maxX;
	}

	public double getMinY() {
		return minY;
	}

	public void setMinY(double minY) {
		this.minY = minY;
	}

	public double getMaxY() {
		return maxY;
	}

	public void setMaxY(double maxY) {
		this.maxY = maxY;
	}

	public double getIntX() {
		return intX;
	}

	public void setIntX(double intX) {
		this.intX = intX;
	}

	public double getIntY() {
		return intY;
	}

	public void setIntY(double intY) {
		this.intY = intY;
	}

	public int getDimX() {
		return dimX;
	}

	public void setDimX(int dimX) {
		this.dimX = dimX;
	}

	public int getDimY() {
		return dimY;
	}

	public void setDimY(int dimY) {
		this.dimY = dimY;
	}

	@Override
	public RSLocation getIndex(RawLocation raw) {
		if(raw != null){
			return getIndex(raw.getX(),raw.getY());
		}
		return null;
	}

	public RSLocation getIndex(double xRaw, double yRaw){
		int x = getIdX(xRaw);
		int y = getIdY(yRaw);
		if(x!=-1 && y!=-1){
			return new RSLocation(x,y,getRSId());
		}
		return null;
	}
	
	@Override
	public RawLocation getCoordinate(RSLocation loc) { //return the centroid of the cell
		if(loc!=null){
			return getCoordinate(loc.getX(),loc.getY());
		}
		return null;
	}

	public RawLocation getCoordinate(int xIndex, int yIndex){ //return the cenroid fo the cell
		double x = getValX(xIndex);
		double y = getValY(yIndex);
		if(x!=-1 && y!=-1){
			return new RawLocation(x,y);
		}
		return null;
	}
	
	@Override
	public ArrayList<RSLocation> getNeighborLocation(RSLocation loc) {
		return getNeighbor(loc).getNeighborLocations();
	}

	@Override
	public Neighbor getNeighbor(RSLocation loc){
		if(neighbors[loc.getX()][loc.getY()]==null){
			
			Neighbor neighbor = new Neighbor();
		
			int x0 = Math.max(0, loc.getX()-1);
			int x1 = Math.min(dimX-1, loc.getX()+1);
			int y0 = Math.max(0, loc.getY()-1);
			int y1 = Math.min(dimY-1, loc.getY()+1);
			int rs = this.getRSId(); //maybe changed without rs
			
			for(int x=x0;x<=x1;x++){
				for(int y=y0;y<=y1;y++){
					int dir = computeDirectionIndex(x-loc.getX(),y-loc.getY());
					neighbor.add(new RSLocation(x,y,rs), dir);
				}
			}
			neighbors[loc.getX()][loc.getY()] = neighbor;
			return neighbor;
		}else{
			return neighbors[loc.getX()][loc.getY()];
		}		
		
	}
	

	/**
	 * 0,1,2, --> increases
	 * 3,4,5, 
	 * 6,7,8,
	 * 
	 * assume 3x3 boxes
	 * @param xDir (-1:1)
	 * @param yDir (-1:1)
	 * @return
	 */
	private int computeDirectionIndex(int xDir, int yDir){
		xDir+=1; //(0:2)
		yDir+=1; //(0:2)	
		return xDir*3+yDir;
	}
	
	private int getIdX(double valX) {
		int id = -1;
		if(valX>=minX && valX<=maxX){
			id = (int)((valX-minX)/intX);
		}
		return id;
	}

	private int getIdY(double valY) {
		int id = -1;
		if(valY>=minY && valY<=maxY){
			id = (int)((valY-minY)/intY);
		}
		
		return id;
	}
	
	private double getValX(int idX) { //return the center of the interval
		double val = -1;
		if(idX >=0){
			val = Math.min(minX + idX*intX + 0.5 * intX, maxX);
		}
		return val;
	}

	private double getValY(int idY) { //return the center of the interval
		double val = -1;
		if(idY >=0){
			val = Math.min(minY + idY*intY + 0.5 * intY, maxY);
		}
		return val;
	}


	@Override
	public ArrayList<RSLocation> getAllLocations() {
		ArrayList<RSLocation> allLocations = new ArrayList<RSLocation>();
		for(int x=0; x<dimX; x++){
			for(int y=0; y<dimY; y++){
				allLocations.add(new RSLocation(x,y,getRSId()));
			}
		}
		return allLocations;
	}
	
	@Override
	public ArrayList<String> getAllLocationsStr() {
		ArrayList<String> allLocationsStr = new ArrayList<String>();
		for(int x=0; x<dimX; x++){
			for(int y=0; y<dimY; y++){
				//new RSLocation(x,y,getRSId())
				allLocationsStr.add(x+","+y+","+getRSId());
			}
		}
		return allLocationsStr;
	}
	

	@Override
	public int getSize(){
		return dimX*dimY;
	}
	
	public int getAveNeighborNum(){
		return 9;
	}


	@Override
	public String toString() {
		return "GridRS [intX=" + intX + ", intY=" + intY + "]";
	}
}
