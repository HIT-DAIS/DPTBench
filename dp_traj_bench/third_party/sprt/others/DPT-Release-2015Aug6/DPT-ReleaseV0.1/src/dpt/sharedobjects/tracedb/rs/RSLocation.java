package dpt.sharedobjects.tracedb.rs;
import dpt.sharedobjects.tracedb.Location;

public class RSLocation extends Location{
	private int x;
	private int y;
	private int rs;
	
	public RSLocation(int x, int y, int rs){
		this.x = x;
		this.y = y;
		this.rs = rs;
	}
	
	public RSLocation(String xyrs){
		String[] temp = xyrs.split(",");
		this.x = Integer.parseInt(temp[0]);
		this.y = Integer.parseInt(temp[1]);
		this.rs = Integer.parseInt(temp[2]);
	}
	
	public int getX() {
		return x;
	}

	public void setX(int x) {
		this.x = x;
	}

	public int getY() {
		return y;
	}

	public void setY(int y) {
		this.y = y;
	}

	public int getRs() {
		return rs;
	}

	public void setRs(int rs) {
		this.rs = rs;
	}

	@Override
	public int hashCode() {
		final int prime = 31;
		int result = 1;
		result = prime * result + rs;
		result = prime * result + x;
		result = prime * result + y;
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
		RSLocation other = (RSLocation) obj;
		if (rs != other.rs)
			return false;
		if (x != other.x)
			return false;
		if (y != other.y)
			return false;
		return true;
	}
	
	@Override
	public String toString(){
		//return "("+x+","+y+","+rs+")"; //format (x,y,rs)
		return x+","+y+","+rs;
	}		
	
}
