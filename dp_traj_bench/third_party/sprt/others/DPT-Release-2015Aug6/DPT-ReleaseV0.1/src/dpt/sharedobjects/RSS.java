package dpt.sharedobjects;
import java.util.*;

import dpt.sharedobjects.tracedb.rs.RSLocation;

public abstract class RSS {
	RS[] rss;
	double minX,maxX;  
	double minY,maxY;

	public RSS(double minX,double maxX, double minY, double maxY){
		this.minX = minX;
		this.maxX = maxX;
		this.minY = minY;
		this.maxY = maxY;
	}
	
	public RS[] getRSS(){
		return rss;
	}

	@Override
	public String toString() {
		return "RSS [rss=" + Arrays.toString(rss) + ", minX=" + minX
				+ ", maxX=" + maxX + ", minY=" + minY + ", maxY=" + maxY + "]";
	}

	public int getSize(){
		return rss.length;
	}
	
	public RS getRSbyID(int id){
		if(id<rss.length){
			return rss[id];
		}
		return null;
	}
	
	public double getMinX(){
		return minX;
	}
	
	public double getMaxX(){
		return maxX;
	}
	
	public double getMinY(){
		return minY;
	}
	
	public double getMaxY(){
		return maxY;
	}
	abstract public RSLocation getParent(RSLocation loc, int parRsId);
	
	abstract public ArrayList<RSLocation> getChildren(RSLocation loc, int childRsId);
	
}
