package dpt.phases;

import java.util.ArrayList;
import java.util.Iterator;

import dpt.sharedobjects.*;
import dpt.sharedobjects.forest.*;
import dpt.sharedobjects.tracedb.*;
import dpt.sharedobjects.tracedb.raw.*;
import dpt.sharedobjects.tracedb.rs.*;

public class TraceSample{
	RSEvent_RealStop realStop = new RSEvent_RealStop();
	RSEvent_FalseStop falseStop = new RSEvent_FalseStop();
	RSEvent_RealStart realStart = new RSEvent_RealStart();
	RSEvent_FalseStart falseStart = new RSEvent_FalseStart();
		
	int[] stopType = new int[6];
	String[] stopTypeStr = new String[6];

	int rsId=0;
	RSS rss;
	double[] rsCdf;
	double[] directionWeight;
	DirectionWindow window;
	
	double directionIncrRatio = 1.05;
	boolean useDir = false;
	int windowSize = 5;
	double stoppingProb = 0.01;
	
	//for debugging on uniform sampling frequency:
	int uniformSampleFrequency = 0;
	int[] rsJumpFreq = new int[6]; 
	int[] rsSampleFreq = new int[6];
	
	
	public void setIncrRatio(double ratio, boolean useDir){
		this.directionIncrRatio = ratio;
		this.useDir =  useDir;
	}
	
	public void setWindowSize(int size){
		this.windowSize = size;
		System.err.println("window size is " + size);
	}

	public TraceDatabase sample(Forest forest, int totalPersonNum, int maxTime) {
		System.err.println("***Start creating synthetic traces***");
		TraceDatabase trace = new TraceDatabase();
		rss = forest.getRSS();
		computeStoppingProb(forest);
		
		rsCdf = computeRsCdf(forest);
		
		for(int personId=0; personId< totalPersonNum; personId++){
			if(personId%100==0){
				System.err.print("*"+personId);
			}
			if(personId%1000==0){
				System.err.println();
			}

			Trajectory traj = createRawTrajectory(forest,maxTime);
			trace.addTraj(personId,traj);
			
			
		}
		
		System.err.println("\n***Complete creating synthetic traces***");

		return trace;	
	}

	/**
	 * create raw trajectory <maxTime based on forest
	 * @param forest
	 * @param maxTime
	 * @return
	 */
	private Trajectory createRawTrajectory(Forest forest, int maxTime){
		window = new DirectionWindow(windowSize);
		
		rsId = sampleStartingRS(); //using realstart node at each RSTree to sample which rs to start with
		//System.err.println("RS: " + rsId);

		RSTree tree=forest.getRSTree(rsId);
		RSNode startNode = createRealStartNode(tree.getHeight()-1);
		
		
		Trajectory rawTraj = new Trajectory(); 
		RSNode lastNode = addRawSegmentRSTree(rawTraj, forest.getRSTree(rsId), maxTime, startNode);
		
		RSLocation loc;
		while(rawTraj.getLength()<=maxTime && lastNode!=null){

			if(lastNode.getLastStr().equals(realStop.toString())){ //stopped at real stop symbol
				rawTraj.removeLastEvent(); //remove realStop symbol
				stopType[0]=stopType[0]+1;				
				return rawTraj;
				
			} else if(lastNode.getTransitionType()<0){ //move to a finer reference system
				int oldRsId = rsId;
				rsId = oldRsId + lastNode.getTransitionType();
				rsJumpFreq[rsId] = rsJumpFreq[rsId] + 1; 
				assert !outOfRange(rsId): "out of range";
				
				//continue sampling using falseStart of this location in current rs
				loc = new RSLocation(lastNode.getLastStr());
				
				double[] direction4 = get4DirectionWeight();						
				//double[] direction4 = {1,1,1,1};
				ArrayList<RSLocation> children = forest.getRSS().getChildren(loc, rsId); 
				//get a list of possible children in the sampled direction								
				startNode = sampleFalseStart(forest.getRSTree(rsId), maxTime, children, loc, direction4); //add false start, and sample from those children

				//not add false start node in the new rs in the raw trajectory, as it is just a change of a speed
				lastNode = addRawSegmentRSTree(rawTraj, forest.getRSTree(rsId),maxTime, startNode);
				
			} else if(lastNode.getTransitionType() >0 ){ //move to a coarser reference system
				int oldRsId = rsId;
				rsId = oldRsId + lastNode.getTransitionType();
				
				rsJumpFreq[rsId] = rsJumpFreq[rsId] + 1; 
				assert !outOfRange(rsId): "out of range";

				//continue sample using falseStart of this location in current rs
				loc = new RSLocation(lastNode.getLastStr()); 
				loc = forest.getRSS().getParent(loc, rsId); 				
				startNode = createFalseStartNode(tree.getHeight()-1,loc);
				
				//not add false start node in the new rs in the raw trajectory, as it is just a change of a speed
				lastNode = addRawSegmentRSTree(rawTraj, forest.getRSTree(rsId),maxTime, startNode);

			}
		}
	
		if(lastNode==null){
			stopType[2]=stopType[2]+1;
		}else if(rawTraj.getLength()==(maxTime+1)){
			stopType[1]=stopType[1]+1;
		}
		
		return rawTraj;
	}
	
	
	
	/**
	 * same setting as GridRS.java
	 * 0,1,2, --> y increases
	 * 3,4,5, 
	 * 6,7,8,
	 * going down x increases
	 * 
	 * (x,y)
	 * (-1,-1) (-1, 0) (-1,+1)
 	 * (0,-1)  (0, 0)  (0,+1)
	 * (+1,-1) (+1, 0) (+1,+1)

	 * the whole direction is not same as xy-graph
	 * 
	 * ==> 
	 * 0,1
	 * 2,3
	 */
	private double[] get4DirectionWeight(){
		double[] direction4 = new double[4];
		direction4[0] = directionWeight[0] + directionWeight[1] + directionWeight[3];
		direction4[1] = directionWeight[1] + directionWeight[2] + directionWeight[5];
		direction4[2] = directionWeight[3] + directionWeight[6] + directionWeight[7];
		direction4[3] = directionWeight[5] + directionWeight[7] + directionWeight[8];
		return direction4; 
	}
	
	/**
	 * changing speed to a finer reference system, sample for the children of the original coarser cell
	 * @param tree
	 * @param maxTime
	 * @param children
	 * @return
	 */
	private RSNode sampleFalseStart(RSTree tree, int maxTime, ArrayList<RSLocation> children, 
			RSLocation currLoc, double[] direction4Weight){
		
		GridRS currRS = (GridRS)rss.getRSbyID(currLoc.getRs());
		GridRS childRS = (GridRS)rss.getRSbyID(children.get(0).getRs());
		RawLocation raw = currRS.getCoordinate(currLoc);
		RSLocation middleChild = childRS.getIndex(raw);
		
		double[] pdf = new double[children.size()];
		
		for(int i=0; i<children.size(); i++){
			RSLocation loc = children.get(i);
			RSNode starNode = createFalseStartNode(tree.getHeight()-1, loc);
			int dir = computeDirection4(loc, middleChild.getX(), middleChild.getY());
			pdf[i] = tree.getCount(starNode) * direction4Weight[dir];
		}
		int index = unweightedSample(pdf); 
		//TODO: change to weighted sample
		RSNode startNode = createFalseStartNode(tree.getHeight()-1, children.get(index));
		
		return startNode;
	}
	
	int computeDirection4(RSLocation child, int x, int y){
		int xchild = child.getX();
		int ychild = child.getY();
		if(xchild<x && ychild<y){
			return 0;
		}else if(xchild<x && ychild>=y){
			return 1;
		}else if(xchild>=x && ychild<y){
			return 2;
		}else{
			return 3;
		}
	}
	
	/**
	 * create a segment based on RSTree, from node, ends at falseStop, realStop, changeInRSS, maxTime
	 * @param rawTraj
	 * @param tree
	 * @param maxTime
	 * @param node: the last node added to the rawTraj
	 * @return
	 */
	private RSNode addRawSegmentRSTree(Trajectory rawTraj, RSTree tree, int maxTime, RSNode node){
		//segment start with length 0
		
		while((rawTraj.getLength()<=maxTime) && (node.getTransitionType()==0) && 
				(!node.getLastStr().equals(realStop.toString()))){
			
			//System.out.println(node.getKgram() + "\t"+ tree.getCount(node));

			RSNode childNode = null;
			ArrayList<RSNode> suffixSiblings = new ArrayList<RSNode>(); //suffix chain from the current node till reach a valid suffix parent
			boolean updateSuffix = false;
			
			while(childNode==null){ //because all children of node is pruned out at sampleRSChildWeighted	
				suffixSiblings.add(node);

				if(node.getK()==1 && (tree.getCount(node)<=0 || node.isLeaf())){
					childNode = (RSNode) sample1gramChildNodeWeighted(tree,node); //here will return a non null child node definitely
				}else if(tree.getSuffixParent(node)!=null){ 
					node = tree.getSuffixParent(node); //searched for its suffix before, could be itself if its children are present
					childNode = (RSNode) sampleRSChildNodeWeighted(tree,node);
				}else if(node.getK()==tree.getHeight() || (node.getK()>0 && updateSuffix)){
					String kgram = node.getSuffixStr(); //get suffix
					//System.out.println(node.getKgram()+" --- "+kgram);
					node = new RSNode(node.getK()-1, kgram, 0);		
					
					if(kgram.equals("")){
						if (node.getK()!=0){
							//System.err.println("wrong!!"+node.getK());
						}
					}
					
					childNode = (RSNode) sampleRSChildNodeWeighted(tree,node);
				}else{ 
					childNode = (RSNode) sampleRSChildNodeWeighted(tree,node);
				}
				if(childNode == null){
					updateSuffix = true;
				}else if(childNode.getLastStr().equals(realStart.toString()) 
						|| childNode.getLastStr().equals(falseStart.toString()) ){
					childNode = null;
					updateSuffix = true;
				}

			}
			
				
			//update trajectory and direction window
			RSLocation rsLoc = new RSLocation(childNode.getLastStr());
			if(rsLoc.getRs()>=0){				
				RawLocation rawLoc = rss.getRSbyID(rsId).getCoordinate(rsLoc);
				//System.out.println(rsLoc.toString());
				//System.out.println(rawLoc.getY()/100000 + ","+rawLoc.getX()/100000 +",0");
				rsSampleFreq[rsId] = rsSampleFreq[rsId] + 1;
				rawTraj.addEvent(new RawEvent(rawLoc.getX(),rawLoc.getY()));
				window.addPoint(rawLoc.getX(), rawLoc.getY());
				updateDirectionWeight();
			}else if(rsLoc.getX()==1){ //real stop or false stop 's x value == 1
				rawTraj.addEvent(new RSEvent(rsLoc));
			}
			
			//store suffix parent for later sampling
			if(updateSuffix && node.getK()>0){
				for(int i=0; i < suffixSiblings.size(); i++){
					tree.setSuffixParent(suffixSiblings.get(i), node);
				}
			}

			
			node = childNode;		
		}
		return node;
	}


	/**
	 * sample next node in RSTree, given currNode based on directionWeight
	 * @param tree
	 * @param node: having k >=2
	 * @return
	 */
	private Node sampleRSChildNodeWeighted(RSTree tree, Node node){
		if(node.getK()==0){
			sampleAtRoot(tree);
		}
		
		ArrayList<Node> children = tree.getChildren(node);
		double[] pdf = new double[children.size()];
		double[] weights = new double[children.size()];
		int sampleIndex=0;
		
		RSNode child;
		int direction;
		int invalidLoc=-1;
		
		double childrenSum = 0;
		
		for(int i=0; i<children.size(); i++){
			child = (RSNode)children.get(i);
			pdf[i] = tree.getCount(child);
			childrenSum += pdf[i];
			direction = child.getDirection();
			if(direction>=0){
				weights[i] = directionWeight[direction];
			} else if(invalidLoc==-1){
				invalidLoc = i; //assume all valid locations (not false stops...) index of the 1st non location index
			}				
		}
		
		//all children pruned out, set it to be leaf, to avoid repeated actions
		if(childrenSum<=0){
			node.setLeaf(true); 
			return null; 
		}

		
		if(invalidLoc ==0){ //where children are all locations (+real start/false start)
			sampleIndex = unweightedSample(pdf);
		}else if(useDir){ //directed children and has false/real stops, real stop is the last node
			sampleIndex = weightedSample(pdf,weights,invalidLoc); 
		}else{ 
			sampleIndex = unweightedSample(pdf);
		}
			
		return children.get(sampleIndex);		
	}

	/**
	 * sample at root
	 */
	private Node sampleAtRoot(Tree tree){
		ArrayList<Node> children = tree.getChildren(tree.getRoot());
		double[] pdf = new double[children.size()-2];
		for(int i=0; i<pdf.length; i++){
			pdf[i] = tree.getCount(children.get(i));
		}
		return children.get(unweightedSample(pdf));
	}
	
	
	/**
	 * sample at 1-gram level during re-sampling (no children etc.)
	 * @param tree
	 * @param node: k=1, sampling among its neighbor from 1-gram level
	 * @return
	 */
	private Node sample1gramChildNodeWeighted(Tree tree, Node node){
		//System.err.println("1gram");
		//obtain valid 1-gram children node
		ArrayList<Node> children_2gram = tree.getChildren(node);
		ArrayList<Node> children_1gram = new ArrayList<Node>();
		for(int i=0; i<children_2gram.size(); i++){
			RSNode currNode = (RSNode) children_2gram.get(i);
			
			if(currNode.getTransitionType()==0){
				int k = 1;
				String kgram = currNode.getLastStr()+";";		
				int tranType = 0;
				RSNode child = new RSNode(k,kgram,tranType);
				child.setDirection(currNode.getDirection());
				children_1gram.add(child);					
				//children_1gram.add(currNode);
			}
		}

		//sample from those 1gram children node
		double[] pdf = new double[children_1gram.size()];
		double[] weights = new double[children_1gram.size()];
		int sampleIndex=0;
		RSNode child;
		int direction;
		int invalidLoc = -1;
		
		
		//if the children sum is 0, just have uniform distribution, as current node is at level 1, cannot go further to root.
		for(int i=0; i<children_1gram.size(); i++){
			child = (RSNode)children_1gram.get(i);
			pdf[i] = tree.getCount(child);
			direction = child.getDirection();
			if(direction>=0){
				weights[i] = directionWeight[direction];
			} else if(invalidLoc==-1){
				invalidLoc = i; //assume all valid locations (not false stops...) 
			}	
		}
		
		if(invalidLoc ==0){ //where children are all locations (+real start/false start)
			sampleIndex = unweightedSample(pdf);
		}else if(useDir){ //directed children and has false/real stops, real stop is the last node
			sampleIndex = weightedSample(pdf,weights,invalidLoc); 
		}else{
			sampleIndex = unweightedSample(pdf);
		}
		
		//Node sampleNode = children_1gram.get(sampleIndex);
		//System.out.println(sampleNode.getKgram());
		return children_2gram.get(sampleIndex); //return currNode + the new sampled location
		
	}

	
	/**
	 * sample which RS to start with
	 * @return
	 */
	private int sampleStartingRS(){
		return sampleCdf(rsCdf, rsCdf.length-1);
	}
	
	/**
	 * given pdf[0:invalidIndex] *weight, pdf[invalidIndex:end]*ratio
	 * @param pdf
	 * @param weight
	 * @param invalidIndex: index for stopping symbol
	 * @return
	 */
	private int weightedSample(double[] pdf, double[] weight, int invalidIndex){
		//printArr(pdf);
		//printArr(weight);
		//System.out.println("weighted sample");
		//multiply pdf with corresponding weight
		double oldValidLoc = 0;
		double newValidLoc = 0;
		for(int i=0; i<invalidIndex; i++){
			oldValidLoc += pdf[i];
			pdf[i] = pdf[i]*weight[i];
			newValidLoc += pdf[i];
		}
		double invalidSum = 0;
		for(int i=invalidIndex; i<pdf.length; i++){
			invalidSum += pdf[i];
		}
		
		if(oldValidLoc!=0){
			//maintain the ratio between the valid locations and invalid locations
			double ratio = newValidLoc /oldValidLoc;
			for(int i=invalidIndex; i<pdf.length;i++){
				pdf[i] = pdf[i]*ratio;
				newValidLoc += pdf[i];
			}
		}
		
		if(newValidLoc<=0 && invalidSum<=0){ //need uniform sample, has real stop as the last one in pdf[]
			pdf = uniformDistr(pdf, weight);
		}else if(invalidSum<=0){ //valid locations has counts, but real stop as the last one in pdf[] is 0, we need assign prob to stop trajectory
			pdf[invalidIndex] = newValidLoc /(1-stoppingProb) * stoppingProb;
		}
		
		int sampleIndex = unweightedSample(pdf);
		return sampleIndex;
	}
	
	/**
	 * 
	 * @param pdf
	 * @param weight
	 * @return
	 */
	private double[] uniformDistr(double[] pdf, double[] weight){
		uniformSampleFrequency++;
		double newValidLoc = 0;
		for(int i=0; i<pdf.length-1;i++){
			pdf[i] = (1.0-stoppingProb)/(pdf.length-1)*weight[i];
			newValidLoc += pdf[i];
		}
		pdf[pdf.length-1] = stoppingProb * newValidLoc / (1.0-stoppingProb); 
		//for real stop //TODO: need replace by a noisy average length
		return pdf;
	}
	
	/**
	 * sampled based on pdf: not necessary normalized
	 * @param pdf
	 * @return
	 */
	private int unweightedSample(double[] pdf){
		double sum=0;
		for(int i=0; i<pdf.length; i++){
			sum += pdf[i];
		}

		if(sum==0){ //uniform random sample
			return (int)(Math.random() * pdf.length);
		}
		
		//sample
		double randomCount = Math.random() * sum;
		sum=0;
		for(int i=0; i<pdf.length; i++){
			sum += pdf[i];
			if(sum>=randomCount){
				return i;
			}
		}		
		return pdf.length-1;
	}

	/**
	 * sampled based on cdf (normalized)
	 * @param cdf
	 * @param lastResort
	 * @return
	 */
	private int sampleCdf(double[] cdf, int lastResort){
		double p = Math.random();
		
		for(int i=0; i<cdf.length; i++){
			if(p<=cdf[i]){
				return i;
			}
		}
		return lastResort;
	}

	/**
	 * add height-1 gram realStart symbol
	 * @param k
	 * @return
	 */
	private RSNode createRealStartNode(int k){
		String startGram ="";
		for(int i=0; i<k; i++){
			startGram += realStart.toString()+";";
		}
		return new RSNode(k,startGram,0);
	}
	
	
	/**
	 * add height-1 gram falseStart symbol
	 * @param k
	 * @param start
	 * @return
	 */
	private RSNode createFalseStartNode(int k, RSLocation start){
		String startGram = "";
		rsId = start.getRs();
		for(int i=0; i<k-1; i++){
			startGram += falseStart.toString()+";";
		}
		startGram += start.toString()+";";	
		return new RSNode(k,startGram,0);
	}

	/**
	 * 0,1,2,
	 * 3,4,5,
	 * 6,7,8,
	 */	
	private void updateDirectionWeight(){
		double[] weightsPower = window.getWeights();
		//printArr(weightsPower);
		directionWeight = new double[9];
		for(int i=0; i<directionWeight.length; i++){
			directionWeight[i] = Math.pow(directionIncrRatio, weightsPower[i]);
		}
		//printArr(directionWeight);
	}

	
	/**
	 * compute cdf of real starts among reference systems
	 * @param forest
	 * @return
	 */
	private double[] computeRsCdf(Forest forest){
		double[] realStartCounts = new double[forest.getRSS().getSize()];
		double totalCount = 0;
		for(int i=0; i<realStartCounts.length; i++){
			RSNode realStartNode = new RSNode(1,realStart.toString() +";",0);
			RSTree rsTree = forest.getRSTree(i);
			double count = rsTree.getCount(realStartNode); 
			totalCount += count ;
			realStartCounts[i] = totalCount;
		}
		for(int i=0; i<realStartCounts.length; i++){
			realStartCounts[i] = realStartCounts[i]/totalCount;
		}
		return realStartCounts;
	}

	
	/**
	 * a noisy stopping prob at global level, for uniform sampling (but may be removed)
	 * @param forest
	 */
	private void computeStoppingProb(Forest forest){
		double total = 0;
		double stopping = 0;
		for(int i=0; i<forest.getRSS().getSize(); i++){
			RSTree tree = forest.getRSTree(i);
			total += tree.getCount(tree.getRoot());
			
			Iterator<Node> nodesBy2 =tree.getNodeByK(2);
			while(nodesBy2.hasNext()){
				Node node = nodesBy2.next();
				if(node.getLastStr().equals(realStop.toString())){
					stopping += tree.getCount(node);
				}
			}
		}
		
		stoppingProb = stopping/total;
		//System.err.println("stopping prob is "+stoppingProb); 		
	}

	
	private boolean outOfRange(int rsId){
		if(rsId<0 ||rsId >= rss.getSize()){
			stopType[3]=stopType[3]+1;
			return true;
		}
		return false;
	}

	

	
}
