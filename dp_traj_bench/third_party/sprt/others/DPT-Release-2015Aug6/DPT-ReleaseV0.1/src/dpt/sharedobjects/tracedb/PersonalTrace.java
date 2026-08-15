package dpt.sharedobjects.tracedb;

import java.util.ArrayList;

public class PersonalTrace {
	private ArrayList<Trajectory> trace;
	
	public PersonalTrace(){
		trace = new ArrayList<Trajectory>();
	}
	
	
	public void addTraj(Trajectory t){
		trace.add(t);
	}	

	public void addTraj(int id, Event e){
		
		if(trace.size()<=id){
			trace.add(new Trajectory());
		}
		trace.get(id).addEvent(e);
	}
	
	public void addTraj(int id, ArrayList<Event> elist){
		if(trace.size()<=id){
			trace.add(new Trajectory());
		}
		for(int i=0; i<elist.size(); i++){
			trace.get(id).addEvent(elist.get(i));
		}
	}
	
	public Trajectory getTrajectory(int id){
		if(trace.size() > id){
			return trace.get(id);
		} else{
			return null;
		}
	}
	
	public int getSize(){
		return trace.size();
	}
	
}
