package dpt.sharedobjects.tracedb;
import java.util.ArrayList;
import dpt.sharedobjects.tracedb.rs.RSEvent;
import dpt.sharedobjects.tracedb.rs.RSLocation;

public class TraceDatabase {
	private ArrayList<PersonalTrace> db;

	public TraceDatabase(){
		db = new ArrayList<PersonalTrace>();
	}
	
	public TraceDatabase(int size){
		db = new ArrayList<PersonalTrace>(size);
	}
	
	public void addTrace(int personId, PersonalTrace trace){
		db.add(personId,trace); //add new individual
	}	

	public void addTraj(int personId, Trajectory t){
		//assume input has personId increment
		if(db.size()<=personId){
			db.add(new PersonalTrace());
			//addTrace(personId,new PersonalTrace());
		} 

		if(personId >=db.size()){
			System.err.println("exceeding personID " + personId+", size is "+personId);
			return;
		}

		db.get(personId).addTraj(t); //add new trajectory
	}
	
	public void addEvent(int personId, int trajId, Event e){		
		if(db.size()<=personId){
			db.add(new PersonalTrace());
			//addTrace(personId,new PersonalTrace());
		}
		
		if(personId >=db.size()){
			System.err.println("exceeding personID " + personId);
			return;
		}
		
		db.get(personId).addTraj(trajId, e); 
	}
	
	
	public void addEvents(int personId, int trajId, ArrayList<Event> elist){
		if(db.size()<=personId){
			db.add(new PersonalTrace());
		}
		db.get(personId).addTraj(trajId,elist);
	}
	
	public PersonalTrace getPersonalTrace(int personId){
		if(db.size() > personId){
			return db.get(personId);
		} else{
			return null;
		}
	}
		
	public int getSize(){
		return db.size();
	}
	
	public double[] getLengthInfo(){
		double totalLength=0;
		double maxLength =0;
		double minLength = 10000;
		for(int personId=0; personId<db.size(); personId++){
			PersonalTrace trace = getPersonalTrace(personId);
			for(int trajId=0; trajId<trace.getSize(); trajId++){
				int length = trace.getTrajectory(trajId).getLength();
				if(length>0){
					totalLength = totalLength +length;
					maxLength = Math.max(maxLength,  length);
					minLength = Math.min(minLength, length); 
				}
			}
		}
		double[] lengthInfo = {totalLength, maxLength, minLength};
		return lengthInfo;		
	}

	public int[] getLengthHist(int[] lenHist){
		for(int personId=0; personId<db.size(); personId++){
			PersonalTrace trace = getPersonalTrace(personId);
			for(int trajId=0; trajId<trace.getSize(); trajId++){
				int length = trace.getTrajectory(trajId).getLength();
				if(length>0 && length < lenHist.length){
					lenHist[length] = lenHist[length]+1; 
				}
			}
		}		
		return lenHist;
	}
	
	public double getAverageLength(){
		double totalLength=0;
		double totalTrajNum=0; 
		for(int personId=0; personId<db.size(); personId++){
			PersonalTrace trace = getPersonalTrace(personId);
			for(int trajId=0; trajId<trace.getSize(); trajId++){
				int length = trace.getTrajectory(trajId).getLength();
				if(length>0){
					totalLength = totalLength +length;
					totalTrajNum++;
				}
			}
		}
		double average = totalLength/totalTrajNum;
		System.err.println("average length:\t"+average + " for " + totalTrajNum + " trajectories");
		return average;
	}
	
	public void reportTraceLength(int rssSize){
		int lengthRS = 0;
		int lengthSeg = 0;
		int lengthfull = 0;
		int rs1,rs2;
		int[][] lengthRSArr = new int[60][rssSize];
		int[] lengthSegArr = new int[60];
		int[] lengthFullArr = new int[60];
		
		for(int personId=0; personId<db.size(); personId++){
			PersonalTrace trace = getPersonalTrace(personId);
			for(int trajId=0; trajId <trace.getSize(); trajId++){
				Trajectory traj = trace.getTrajectory(trajId);
				lengthRS = 0;
				lengthSeg = 0;
				lengthfull = 0;
				rs1 = ((RSLocation)traj.getEvent(0).getLoc()).getRs();
				for(int j=1; j<traj.getLength(); j++){
					lengthfull++;
					RSEvent event = (RSEvent) traj.getEvent(j+1);
					if(event!=null){
						RSLocation loc = (RSLocation)event.getLoc();
						rs2 = loc.getRs();
						if(rs2<0){
							break;
						}
						
						if(rs2==rs1){
							lengthRS++;
							lengthSeg++;
						} else if(Math.abs(rs2-rs1)==1){
							lengthSeg++;
							lengthRSArr[lengthRS][rs1]= lengthRSArr[lengthRS][rs1]+1;
							lengthRS = 0;
						} else{
							lengthSegArr[lengthSeg] = lengthSegArr[lengthSeg]+1;
							lengthSeg =0;
						}
						rs1 = rs2;
					}else{
						break;
					}
				}
				//if(lengthRS>0){
					lengthRSArr[lengthRS][rs1]= lengthRSArr[lengthRS][rs1]+1;
				//}
				//if(lengthSeg>0){
					lengthSegArr[lengthSeg] = lengthSegArr[lengthSeg]+1;
				//}
				lengthFullArr[lengthfull] = lengthFullArr[lengthfull]+1; 
			}
		}	
		System.err.println("Full length: ");
		double length=0;
		double size=0;
		for(int i=0; i<lengthFullArr.length;i++){
			length += lengthFullArr[i]*i;
			size+=lengthFullArr[i];
			//System.err.println(i+"\t"+lengthFullArr[i]);
		}
		System.err.println(length/size);

		
		System.err.println("Segment Length: ");
		length=0;
		size=0;
		for(int i=0; i<lengthSegArr.length;i++){
			length += lengthSegArr[i]*i;
			size+=lengthSegArr[i];
			//System.err.println(i+"\t"+lengthSegArr[i]);
		}
		System.err.println(length/size);
		
		
		System.err.println("Gram Length in each rs: ");
		double[] lengths = new double[rssSize];
		double[] sizes = new double[rssSize];
		
		for(int i=0; i<lengthRSArr.length;i++){
			//System.err.print(i);
			for(int j=0; j<lengthRSArr[0].length; j++){
				//System.err.print("\t"+lengthRSArr[i][j]);
				lengths[j] += lengthRSArr[i][j]*i;
				sizes[j] += lengthRSArr[i][j];
			}
			//System.err.println();
		}
		for(int i=0; i<lengths.length; i++){
			System.err.println(lengths[i]/sizes[i]);
		}
		
	}
	

}
