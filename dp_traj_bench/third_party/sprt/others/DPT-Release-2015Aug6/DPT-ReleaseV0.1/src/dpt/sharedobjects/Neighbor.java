package dpt.sharedobjects;

import java.util.ArrayList;
import dpt.sharedobjects.tracedb.rs.RSLocation;


public class Neighbor {
	private ArrayList<RSLocation> neighborLoc;
	private ArrayList<Integer> direction;
	
	public Neighbor(){
		neighborLoc = new ArrayList<RSLocation>();
		direction = new ArrayList<Integer>();
	}
	
	public void add(RSLocation loc, int dir){
		neighborLoc.add(loc);
		direction.add(dir);
	}
	
	public int size(){
		return neighborLoc.size();
	}
	
	public RSLocation getLocation(int i){
		if(i<size()){
			return neighborLoc.get(i);
		}else{
			System.err.println("out of index for neighbor");
			return null;
		}
	}
	
	public int getDirection(int i){
		if(i<size()){
			return direction.get(i);
		}else{
			System.err.println("out of index for neighbor");
			return -1;
		}		
	}

	public ArrayList<RSLocation> getNeighborLocations() {
		return neighborLoc;
	}
}
