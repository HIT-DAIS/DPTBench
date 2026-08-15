package dpt.sharedobjects;

import java.util.ArrayList;

import dpt.sharedobjects.tracedb.raw.RawLocation;
import dpt.sharedobjects.tracedb.rs.RSLocation;

public class GridRSS extends RSS {
	
	public GridRSS(double minX, double maxX, double minY, double maxY, double[] speedArr) {
		super(minX, maxX, minY, maxY);
		super.rss = new GridRS[speedArr.length];
		for(int i=0; i<speedArr.length; i++){
			rss[i] = new GridRS(i, minX, maxX, minY, maxY, speedArr[i], speedArr[i]);
		}
	}
	
	@Override
	public RSLocation getParent(RSLocation loc, int parRsId) {
		//get location in coarser rs
		int currRSId = loc.getRs();
		if(parRsId<getSize()){
			RawLocation raw = rss[currRSId].getCoordinate(loc);
			return rss[parRsId].getIndex(raw);
		}				
		return null;
	}

	@Override
	public ArrayList<RSLocation> getChildren(RSLocation loc, int childRsId) {
		//get locations in finer rs (with id = childRsId)
		ArrayList<RSLocation> children = new ArrayList<RSLocation>();

		int currRSId = loc.getRs();
		
		if(childRsId>=0 && currRSId < rss.length){
			GridRS currRS = (GridRS) rss[currRSId];
			GridRS childRS = (GridRS) rss[childRsId];
			RawLocation raw = currRS.getCoordinate(loc);
			double x0 = Math.max(this.minX,raw.getX()-currRS.getIntX()/2.0 + childRS.getIntX()/2.0); //leftmost
			double x1 = Math.min(this.maxX,raw.getX()+currRS.getIntX()/2.0 - childRS.getIntX()/2.0); //rightmost
			double y0 = Math.max(this.minY,raw.getY()-currRS.getIntY()/2.0 + childRS.getIntY()/2.0); //upmost
			double y1 = Math.min(this.maxY,raw.getY()+currRS.getIntY()/2.0 - childRS.getIntY()/2.0); //downmost
			
			RSLocation loc0 = rss[childRsId].getIndex(new RawLocation(x0,y0));
			RSLocation loc1 = rss[childRsId].getIndex(new RawLocation(x1,y1));
			
			for(int x=loc0.getX(); x<=loc1.getX();x++){
				for(int y=loc0.getY(); y<=loc1.getY();y++){
					children.add(new RSLocation(x,y,childRsId));
				}
			}
			return children;
		}
		return children;
	}
	

	

	public int getAveChildrenNum(int parRsId, int childRsId){
		//geometric reference
		double xFactor = ((GridRS) rss[parRsId]).getIntX() / ((GridRS) rss[childRsId]).getIntX();
		double yFactor = ((GridRS) rss[parRsId]).getIntY() / ((GridRS) rss[childRsId]).getIntY();
		return (int)(xFactor * yFactor);
	}

}
