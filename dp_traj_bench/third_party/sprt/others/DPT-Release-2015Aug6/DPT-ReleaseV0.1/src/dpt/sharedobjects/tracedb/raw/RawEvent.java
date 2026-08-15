package dpt.sharedobjects.tracedb.raw;

import dpt.sharedobjects.tracedb.Event;


public class RawEvent extends Event {
	//Location loc: lat, long
	//Time time

	public RawEvent(double x, double y){
		super(new RawLocation(x,y));
	}
	
	@Override
	public int hashCode() {
		final int prime = 31;
		int result = 1;
		result = prime * result + ((loc == null) ? 0 : loc.hashCode());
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
		Event other = (Event) obj;
		if (loc == null) {
			if (other.getLoc() != null)
				return false;
		} else if (!loc.equals(other.getLoc()))
			return false;
		return true;
	}
	
	
}
