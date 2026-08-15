package dpt.sharedobjects.tracedb;

import java.util.ArrayList;
import dpt.sharedobjects.tracedb.Event;

public class Trajectory {
	private ArrayList<Event> t;	

	public Trajectory(){
		t = new ArrayList<Event>();
	}
	
	public void addEvent(Event e){
		t.add(e);
	}
					
	public Event getEvent(int time){
		if(time>=t.size()){
			return null;
		}else{
			return t.get(time);
		}
	}
		
	public Event getLastEvent(){
		if(t.size() >0){
			return t.get(t.size()-1);
		}
		return null;
	}
	
	public int getLength(){
		return t.size();
	}

	public boolean removeLastEvent(){
		if(t.size()>0){
			t.remove(t.size()-1);
			return true;
		}
		return false;
	}
	
	public boolean removeFirstEvent(){
		if(t.size()>0){
			t.remove(0);
			return true;
		}
		return false;		
	}
	
	public boolean removeEvent(int index){
		if(index<t.size()){
			t.remove(index);
			return true;
		}
		return false;
	}
	/*
	public KEvents getLastKEvents(int eventNum){
		if(eventNum==0){
			return GlobalConstants.ROOT;
		}
		if(eventNum > t.size()){
			return new KEvents(t.size(),toString());
		}else{
			String trajStr ="";
			for(int i=(t.size()-eventNum); i<t.size(); i++){
				trajStr = trajStr.concat(t.get(i).toString());
			}
			return new KEvents(eventNum,trajStr);
		}
	}
	*/
	
	/*
	public String toString(){
		String trajStr = "";
		for(int i=0; i<t.size();i++){
			trajStr = trajStr.concat(t.get(i).toString());
		}
		return trajStr;
	}
	*/
	
	public String toString(){
		String trajStr = "";
		for(int i=0; i<t.size(); i++){
			trajStr = trajStr + t.get(i).toString()+";";
		}
		return trajStr;
	}
	
}
