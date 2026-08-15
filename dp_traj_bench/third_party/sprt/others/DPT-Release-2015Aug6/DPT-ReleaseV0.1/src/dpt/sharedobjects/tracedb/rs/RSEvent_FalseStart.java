package dpt.sharedobjects.tracedb.rs;

public class RSEvent_FalseStart extends RSEvent {
	/*(x,y,z)
	 * z=-2 for special event
	 * x=0 for start
	 * y=0 for type of start: 0 for real start; 1 for false start;
	 * x=1 for stop
	 * y=0 for type of stop: 0 for real stop; 1 for false stop; 
	 */
	
	
	public RSEvent_FalseStart() {
		super(0, 1, -2);
	}
	
}
