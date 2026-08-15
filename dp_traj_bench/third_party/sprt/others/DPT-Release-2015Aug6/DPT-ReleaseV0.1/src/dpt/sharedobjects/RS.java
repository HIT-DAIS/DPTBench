package dpt.sharedobjects;

import java.util.ArrayList;
import dpt.sharedobjects.tracedb.raw.RawLocation;
import dpt.sharedobjects.tracedb.rs.RSLocation;

public abstract class RS {

	private int rsId;

	public RS(int rsId){
		this.rsId = rsId;
	}
	
	public int getRSId(){
		return rsId;
	}
	
	abstract public RSLocation getIndex(RawLocation raw);
	
	abstract public RawLocation getCoordinate(RSLocation loc);
	
	abstract public ArrayList<RSLocation> getNeighborLocation(RSLocation loc); 
	
	abstract public Neighbor getNeighbor(RSLocation loc); 
	
	abstract public ArrayList<RSLocation> getAllLocations(); 
	
	abstract public ArrayList<String> getAllLocationsStr();
	
	abstract public int getSize();
	
}
