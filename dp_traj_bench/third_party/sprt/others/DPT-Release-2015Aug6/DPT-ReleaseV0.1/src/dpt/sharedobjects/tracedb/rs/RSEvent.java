package dpt.sharedobjects.tracedb.rs;
import dpt.sharedobjects.tracedb.Event;

public class RSEvent extends Event{
	//Location loc: x,y,rs
	//Time time
	RSLocation locTran; //2nd possible location
	
	public RSEvent(int x, int y, int rs){
		super(new RSLocation(x,y,rs));
		locTran = null;
	}
	
	public RSEvent(RSLocation loc){
		super(loc);
		locTran = null;
	}
	
	public RSEvent(int x0, int y0, int rs0, int x1, int y1, int rs1){
		super(new RSLocation(x0,y0,rs0));
		locTran = new RSLocation(x1,y1,rs1);
	}

	public RSLocation getLocTran(){
		return locTran;
	}

	public void addLocTran(int x, int y, int rs){
		locTran = new RSLocation(x,y,rs);
	}
	
	public void setLocTran(RSLocation locTran){
		this.locTran = locTran;
	}

	@Override
	public int hashCode() {
		final int prime = 31;
		int result = super.hashCode();
		result = prime * result + ((locTran == null) ? 0 : locTran.hashCode());
		return result;
	}

	@Override
	public boolean equals(Object obj) {
		if (this == obj)
			return true;
		if (!super.equals(obj))
			return false;
		if (getClass() != obj.getClass())
			return false;
		RSEvent other = (RSEvent) obj;
		if (locTran == null) {
			if (other.locTran != null)
				return false;
		} else if (!locTran.equals(other.locTran))
			return false;
		return true;
	}
	
	@Override
	public String toString(){
		if(locTran==null){
			return loc.toString();
		}else{
			return loc.toString()+"|"+locTran.toString();
			//x1,y1,rs1,x1',y1',rs1';x1,y1,rs1,x1',y1',rs1'
		}
	}
	
}