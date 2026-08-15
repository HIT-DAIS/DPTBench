package dpt.phases;
import dpt.sharedobjects.*;
import dpt.sharedobjects.tracedb.*;
import dpt.sharedobjects.tracedb.raw.*;
import dpt.sharedobjects.tracedb.rs.*;

public class RSTransform{

	RSS rss;

	public double[] countDistr(TraceDatabase standardRawDB, RSS rss){
		this.rss = rss;
		int rssSize = rss.getSize();
		double[] count = new double[rssSize];

		for(int personId=0; personId<standardRawDB.getSize();personId++){
            int totalTraceLength = 0;
            
			PersonalTrace traceRaw = standardRawDB.getPersonalTrace(personId);
			PersonalTrace traceRS = new PersonalTrace();

			for(int trajId=0; trajId<traceRaw.getSize();trajId++){
				Trajectory trajRaw = traceRaw.getTrajectory(trajId);
				totalTraceLength += trajRaw.getLength();
				transform_traj(traceRS, trajRaw);
			}
			
			for(int trajId=0; trajId<traceRS.getSize(); trajId++){
				Trajectory trajRS = traceRS.getTrajectory(trajId);
				for(int i=0; i<trajRS.getLength(); i++){
					RSLocation loc = (RSLocation) trajRS.getEvent(i).getLoc();
					if(loc.getRs()>=0 && totalTraceLength>0){
						count[loc.getRs()] += 1.0/totalTraceLength;
					}
				}
			}
			
		}//end of personalTrace
		
		return count;
	}
	
	
	
	public TraceDatabase rsTransform_db(TraceDatabase standardRawDB, RSS rss){
		this.rss = rss;
		TraceDatabase rsDB = new TraceDatabase();	
		
		//for(int personId=0; personId<1;personId++){
		for(int personId=0; personId<standardRawDB.getSize();personId++){
			PersonalTrace traceRaw = standardRawDB.getPersonalTrace(personId);
			PersonalTrace traceRS = new PersonalTrace();

			for(int trajId=0; trajId<traceRaw.getSize();trajId++){
				Trajectory trajRaw = traceRaw.getTrajectory(trajId);
				transform_traj(traceRS, trajRaw);
			}
			rsDB.addTrace(personId, traceRS);
		}//end of personalTrace
		return rsDB;
	}
	
	private void transform_traj(PersonalTrace trace, Trajectory trajRaw){		
		Trajectory trajRS = new Trajectory();
		trajRS.addEvent(new RSEvent_RealStart());	

		int prevRSId,currRSId = 0; //start with the finest reference system
		int currJump = -1; //if 0, then means 'staying in the same cell of this reference system'
		boolean prevStepsAll0 = false;
		RawLocation prevRawLoc,currRawLoc;
		
		if(trajRaw != null && trajRaw.getLength()>=1){
			currRawLoc = (RawLocation) trajRaw.getEvent(0).getLoc();
		}else{
			return;
		}

		for(int i=1; i<trajRaw.getLength(); i++){
			prevRawLoc = currRawLoc;
			currRawLoc = (RawLocation) trajRaw.getEvent(i).getLoc();
			//System.out.println(prevRawLoc.getY()/100000 +","+prevRawLoc.getX()/100000+",0");
			
			prevRSId = currRSId;			
			if(currJump==0){ //just check previous jump is 0 or not
				prevStepsAll0 =true;
			}else{
				prevStepsAll0 = false;
			}
			
			int[] ans = getRSbyJumpStep(prevRawLoc, currRawLoc, prevRSId, prevStepsAll0);
			currRSId = ans[0];
			currJump = ans[1];
			
			if(i==1){ //as the prevRSId has no valid values at 1st event
				prevRSId = currRSId;
			}
			
			//case 1: currJump <=1: this move could be capture by one of the reference systems
			if(currJump <=1){ //case 1.1: currRSId is same as the prevRSId, continue adding moves at trajRS
				if(currRSId == prevRSId){
					int x= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getX();
					int y= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getY();									
					RSEvent rsEvent = new RSEvent(x,y,currRSId);
					trajRS.addEvent(rsEvent);
					
					//debgugging
					/*
					RSLocation loc = (RSLocation)rsEvent.getLoc();
					RawLocation locRaw = (RawLocation)rss.getRSbyID(loc.getRs()).getCoordinate(loc);
					System.out.println(locRaw.getY()/100000 +","+locRaw.getX()/100000+",0");
					System.out.println(rsEvent.toString());
				//	*/
					
				}
				else{//case 1.2: currRSId is different from prevRSId (speed changes), adding this move to trajRS, start a new trajRS
					int x= rss.getRSbyID(prevRSId).getIndex(prevRawLoc).getX();
					int y= rss.getRSbyID(prevRSId).getIndex(prevRawLoc).getY();									
					RSEvent rsEvent = new RSEvent(x,y,prevRSId);
					trajRS.addEvent(rsEvent); //the same point in prevRS

					//debugging
					/*
					RSLocation loc = (RSLocation)rsEvent.getLoc();
					RawLocation locRaw = (RawLocation)rss.getRSbyID(loc.getRs()).getCoordinate(loc);
					System.out.println(locRaw.getY()/100000 +","+locRaw.getX()/100000+",0");
					System.out.println(rsEvent.toString());
					//*/

					
					x= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getX();
					y= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getY();									
					rsEvent = new RSEvent(x,y,currRSId);
					trajRS.addEvent(rsEvent); //the same point in currRS

					//debugging
					/*
					loc = (RSLocation)rsEvent.getLoc();
					locRaw = (RawLocation)rss.getRSbyID(loc.getRs()).getCoordinate(loc);
					System.out.println(locRaw.getY()/100000 +","+locRaw.getX()/100000+",0");
					System.out.println(rsEvent.toString());
					//*/
					
					
					trace.addTraj(trajRS); //the last two point refer to the same point
					
					//start a new RS
					trajRS = new Trajectory();
					x= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getX();
					y= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getY();									
					rsEvent = new RSEvent(x,y,currRSId);
					trajRS.addEvent(rsEvent);
					
					//debugging
					/*
					loc = (RSLocation)rsEvent.getLoc();
					locRaw = (RawLocation)rss.getRSbyID(loc.getRs()).getCoordinate(loc);
					System.out.println(locRaw.getY()/100000 +","+locRaw.getX()/100000+",0");
					System.out.println(rsEvent.toString());
					 //*/
					
					prevRSId = currRSId;
				}
			} else{
				//case 2: currJump >2: this long move could not even be captured by the coarsest reference system
				//it should not happen if we consider full reference system set, but at non-full reference system set
				//we have to cut the trajectories, adding false start and false end?
				//currRD should be out of the bound of reference system set, i.e to false start and false stop
				//here break this move into coarsest reference systems
				//System.out.println(currRSId);				
				//System.out.println("currJump = "+currJump+":  "+prevRawLoc.getX()+","+prevRawLoc.getY()+" ---"+currRawLoc.getX() +","+currRawLoc.getY());
				
				if(currRSId > prevRSId){ //create a new sub trajectory
					int x= rss.getRSbyID(prevRSId).getIndex(prevRawLoc).getX();
					int y= rss.getRSbyID(prevRSId).getIndex(prevRawLoc).getY();									
					RSEvent rsEvent = new RSEvent(x,y,prevRSId);
					trajRS.addEvent(rsEvent); //the same point in prevRS
					
					x= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getX();
					y= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getY();									
					rsEvent = new RSEvent(x,y,currRSId);
					trajRS.addEvent(rsEvent); //the same point in currRS

					trace.addTraj(trajRS); //the last two point refer to the same point
				}

				prevRSId = currRSId;
				trajRS = new Trajectory();
				int x= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getX();
				int y= rss.getRSbyID(currRSId).getIndex(prevRawLoc).getY();									
				RSEvent rsEvent = new RSEvent(x,y,currRSId);
				trajRS.addEvent(rsEvent);
				
				double xDiff = (currRawLoc.getX()-prevRawLoc.getX())/currJump; 
				double yDiff = (currRawLoc.getY()-prevRawLoc.getY())/currJump;
				
				for(int j=0; j<currJump; j++){
					prevRawLoc.setX(prevRawLoc.getX() + xDiff);
					prevRawLoc.setY(prevRawLoc.getY() + yDiff);
					
					RSLocation tempRsLoc = rss.getRSbyID(currRSId).getIndex(prevRawLoc);
					
					if(tempRsLoc!=null){
						x= tempRsLoc.getX();
						y= tempRsLoc.getY();									
						rsEvent = new RSEvent(x,y,currRSId);
						//System.out.println(rsEvent.toString());
						trajRS.addEvent(rsEvent);
					}
				}
				//System.out.println(prevRawLoc.toString());
				//System.out.println(currRawLoc.toString());
				
				
			}
		}
		
		//add the last event of trajRaw using currRSId
		if(currRawLoc!=null){
			int x= rss.getRSbyID(currRSId).getIndex(currRawLoc).getX();
			int y= rss.getRSbyID(currRSId).getIndex(currRawLoc).getY();									
			RSEvent rsEvent = new RSEvent(x,y,currRSId);
			trajRS.addEvent(rsEvent);
			trajRS.addEvent(new RSEvent_RealStop());
			trace.addTraj(trajRS);	
		}	
	} 
	
	/**
	 * 
	 * @param location: move from
	 * @param location2: move to
	 * @param prevRSId: previous id of reference system 
	 * @param prevStepsAll0: true if previous transitions in reference systems are 0,00 (curr) or 000
	 * @return int[2] = {rsId, jumpSize}
	 */
	private int[] getRSbyJumpStep(RawLocation location,RawLocation location2, int prevRSId, boolean prevStepsAll0){
	
		int[] ans=new int[2]; // rsid, jumpsize
		int rssSize = rss.getSize();
		int currRSId = prevRSId;
		RS rsCurr = rss.getRSbyID(currRSId);

		RSLocation rsLocPrev = rsCurr.getIndex(location);
		RSLocation rsLocCurr = rsCurr.getIndex(location2);

		//debugging code:
		if(rsLocPrev==null || rsLocCurr==null){
			System.err.println("rs: null loc"+ location2.toString());
		}
		
		int jumpSize = jumpSize(rsLocPrev,rsLocCurr);
		//System.err.println(jumpSize);
		
		if(jumpSize==1){
			ans[0] = currRSId;
			ans[1] = jumpSize;
			return ans;
		}
		
		//towards finer reference system if jumpSize=0 (get more precise move)
		while((jumpSize==0) && (prevStepsAll0) && (currRSId>0)){
		//while((jumpSize==0) && (currRSId>0)){
			currRSId--;
			rsCurr = rss.getRSbyID(currRSId);
			rsLocPrev = rsCurr.getIndex(location);
			rsLocCurr = rsCurr.getIndex(location2);
			jumpSize = jumpSize(rsLocPrev,rsLocCurr);
			if(jumpSize>1){
				ans[0] = currRSId+1;
				ans[1] = 0;
				return ans;
			}
		}
		
		if(jumpSize<=1){
			ans[0] = currRSId;
			ans[1] = jumpSize;
			return ans;
		}
		
		//towards coarser reference system if jumpSize>1 (get a jumpSize at most 1 or less)
		while((jumpSize > 1) && (currRSId<(rssSize-1))){
			currRSId++;		
			rsCurr = rss.getRSbyID(currRSId);
			rsLocPrev = rsCurr.getIndex(location);
			rsLocCurr = rsCurr.getIndex(location2);
			jumpSize = jumpSize(rsLocPrev,rsLocCurr);
			if(jumpSize <= 1){
				ans[0] = currRSId;
				ans[1] = jumpSize;
				return ans;
			}
		}
		
		//get coarsest reference system, use the coarsest reference system for the next move
		ans[0] = currRSId;
		ans[1] = jumpSize;		
		return ans;		
	}

	/**
	 * return max(up-down,left-right) move
	 * @param loc0: rs-based location
	 * @param loc1: rs-based location
	 * @return
	 */
	private int jumpSize(RSLocation loc0, RSLocation loc1){
		if(loc0==null ||loc1==null){
			System.err.println("jump: null loc");
		}
		int size = Math.max(Math.abs(loc1.getX()-loc0.getX()), Math.abs(loc1.getY()-loc0.getY()));
		//System.err.println(size);
		return size;
	}
	
}
