package dpt.sharedobjects.tracedb.rs;

import java.util.HashSet;
import java.util.Iterator;

public class RSLocationSet {

	private HashSet<RSLocation> points; 
	
	public RSLocationSet(){
		points = new HashSet<RSLocation>();
	}
	
	public void addPoint(RSLocation loc){
		if(!points.contains(loc)){
			points.add(loc); 
		}
	}
	
	public void addPointSet(RSLocationSet newSet){
		points.addAll(newSet.points);
	}
	
	public HashSet<RSLocation> getPoints(){
		return points;
	}
	
	public Iterator<RSLocation> getIterator(){
		return points.iterator();
	}

	public int size(){
		return points.size();
	}

	public boolean hasPoint(RSLocation loc){
		if(points.contains(loc)){
			return true;
		}
		return false;
	}
	
	public boolean containAllPoints(RSLocationSet locSet){
		return points.containsAll(locSet.points);
	}
	
	public RSLocation removeOneElement(){
		if(points.size()>0){
			RSLocation point = points.iterator().next();
			points.remove(point);
			return point;
		}
		return null;
	}
	
	
	public String print(){
		String setStr = "";
		Iterator<RSLocation> iter = points.iterator();
		while(iter.hasNext()){
			setStr = setStr + iter.next().toString()+";";
		}
		
		return setStr;
	}
	
	@Override
	public String toString() {
		return "RSLocationSet [points=" + points + "]";
	}
	
	@Override
	public int hashCode() {
		final int prime = 31;
		int result = 1;
		result = prime * result + ((points == null) ? 0 : points.hashCode());
		return result;
	}

	@Override
	public boolean equals(Object obj) {
		if (this == obj)
			return true;
		if (obj == null)
			return false;
		if (getClass() != obj.getClass())
			return false;
		RSLocationSet other = (RSLocationSet) obj;
		if (points == null) {
			if (other.points != null)
				return false;
		} else if (!points.equals(other.points))
			return false;
		return true;
	}

}
