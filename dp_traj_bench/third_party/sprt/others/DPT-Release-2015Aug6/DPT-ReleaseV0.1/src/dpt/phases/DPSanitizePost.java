package dpt.phases;

import java.util.ArrayList;
import java.util.Iterator;

import dpt.sharedobjects.forest.Forest;
import dpt.sharedobjects.forest.Node;
import dpt.sharedobjects.forest.NodeAttributes;
import dpt.sharedobjects.forest.NodeTable;
import dpt.sharedobjects.forest.RSNode;
import dpt.sharedobjects.forest.RSTree;
import dpt.sharedobjects.laplace.LaplaceGenerator;


public class DPSanitizePost {
	LaplaceGenerator lapGen;
	int maxKGram;
	int sensitivity;
	int rssSize;
	double delta; //for pruning prob
	double[] geoBudgetByGram; // geometric budget for 1-gram to maxK-gram
	double[][] leafNoiseBySubtreeHeight; //used for pruning threshold computation: two rows: one for location, one for real/false start
	int nonzeroPruneout;
	int zeroPruneout;

	
	public DPSanitizePost(){
		this.lapGen = new LaplaceGenerator();	
		this.delta  = 0.1; //default for pruning parameter 
	}
	
	public void setDelta(double delta){
		this.delta = delta;
	}

	/**
	 * add geometric noise to forest
	 * @param forest
	 * @param totalBudget
	 * @param sensAtLeaves: L * K
	 */
	public Forest addNoise(Forest forest, double totalBudget, int sensAtLeaves){
		sensitivity = sensAtLeaves;
		rssSize = forest.getRSS().getSize();
		maxKGram = forest.getRSTree(0).getHeight(); //assume the maximum height for each tree are all the same
		setGeometricEps(totalBudget, maxKGram); //distribute budget geometric across different levels
		
		for(int i=0; i<rssSize; i++){
			//System.err.println("tree "+i);
			RSTree tree = forest.getRSTree(i);
			//tree.getAllLevelNum();
			//tree.getAllLevelCount();

			addNoiseRSTree(tree, totalBudget, sensAtLeaves);
			//tree.getAllLevelNum();
			//tree.getAllLevelCount();

		}
		return forest;
	}

	/**
	 * averaging noises of parent and children to get smaller noise for parent: useful for geometric noises
	 * @param forest
	 * @return
	 */
	public Forest postParent(Forest forest){ //this forest must be after noise adding,with info on lambda for each node
		for(int i=0; i<rssSize; i++){
			//System.err.println("tree "+i);
			postParentRSTree(forest.getRSTree(i));
		}
		
		return forest;
	}


	public Forest nonnegative(Forest forest){
		for(int i=0; i<rssSize; i++){
			//System.err.println("tree "+i);
			topdownRSTree(forest.getRSTree(i));
		}
		return forest;
	}
	
	/**
	 * add noise to the tree
	 * @param tree
	 * @param totalBudget
	 * @param sensAtLeaves
	 */
	private void addNoiseRSTree(RSTree tree, double totalBudget, int sensAtLeaves){
		NodeTable modifiedNodes = new NodeTable(tree.getHeight());
		
		//step 0: pre-computing noise for threshold estimation later
		estimateLeafNoise(tree);
			
		//step 1: add root (empty) to modifiedNodes, not using its counts for sampling or evaluation
		RSNode root = (RSNode)tree.getRoot();
		modifiedNodes.addNode(root, tree.getCount(root));
		modifiedNodes.setBudgetIndex(root, 0);
		
		//step 2: add noise to 1-gram to height-gram
		for(int k=0; k<tree.getHeight();k++){
			//step 2.2 get a list of parent (either root or noisy parent)
			Iterator<Node> nodesByK = modifiedNodes.getNodesByK(k); 
			nonzeroPruneout=0;
			zeroPruneout = 0;

			while(nodesByK.hasNext()){
				//a parent node
				RSNode currNode = (RSNode)nodesByK.next();
				int parBudgetIndex = modifiedNodes.getBudgetIndex(currNode);

				if(!currNode.isLeaf()){
					//get children of this parent
					ArrayList<Node> children = tree.getChildren(currNode);					
					for(int j=0; j< children.size(); j++){
						RSNode childNode = (RSNode)children.get(j);
						double trueCount = tree.getCount(childNode);
						NodeAttributes attr = addNoiseNode(childNode, parBudgetIndex, trueCount) ;
						if(attr!=null){ //change to assertion
							modifiedNodes.addNode(childNode, attr.getCount());
							modifiedNodes.setBudgetIndex(childNode, attr.getBudgetIndex());
							modifiedNodes.setVar(childNode, attr.getVar());
						}
					}
				} else{
					//subtree is pruned out
				}
			}
			
			//System.err.println("nonzero node pruned out is " +nonzeroPruneout+" at gram "+ (k+1) );
			//System.err.println("zero node pruned out is " +zeroPruneout+" at gram "+ (k+1) );

		}
		tree.setAllNode(modifiedNodes);	
	}
	
	/**
	 * add geometric adaptive noise to a given node
	 * @param node: adding noise to this node
	 * @param parBudgetIndex: the budget index of the parent of this node
	 * @param trueCount: the true count of this node
	 * @return
	 */
	private NodeAttributes addNoiseNode(RSNode node, int parBudgetIndex, double trueCount){
		double budget, lambda, noisyCount, threshold;
		int currBudgetIndex = parBudgetIndex + 1;
		while(!node.isLeaf() && currBudgetIndex < maxKGram){
			budget = getBudgetAtK(currBudgetIndex); // assert parBudgetIndex <= maxK
			lambda = sensitivity/budget;
			noisyCount =  trueCount + lapGen.generateNoise(lambda);
			threshold = computeThreshold(node, currBudgetIndex);
			if(noisyCount > threshold){
				return new NodeAttributes(noisyCount, currBudgetIndex, 2.0*Math.pow(lambda,2)); //third attribute is the variance of the noise used for postprocessing				
			}
			currBudgetIndex++; //pruned away the lowest level of the subtree
		}
		if(currBudgetIndex == maxKGram){ //prune out all its descendants
			node.setLeaf(true);
		}
		if(trueCount>0){
			nonzeroPruneout++;
		}else{
			zeroPruneout++;
		}
		
		if(node.isLeaf()){
			//use all remaining budget to compute the noisy count of the leaf node
			budget = leftBudget(currBudgetIndex);
			lambda = sensitivity/budget;
			noisyCount = trueCount + lapGen.generateNoise(lambda);
			return new NodeAttributes(noisyCount, currBudgetIndex, 2.0*Math.pow(lambda,2));			
		}
		
		return null;
	}


	/**
	 * averaging noises of parent and children to get smaller noise for parent: useful for geometric noises
	 * @param tree
	 */
	private void postParentRSTree(RSTree tree){
		//System.err.println("Before bottom up...");
		tree.getAllLevelCount();
		tree.getAllLevelNum();

		ArrayList<Node> children;
		Iterator<Node> nodesCurrLevel;
		RSNode nodePar, nodeChild;
		double countChild,countPar, newCountPar;

		
		for(int level=1; level< tree.getHeight(); level++){
			double coePar, coeChild;
			
			int k = tree.getHeight()-level; 
			nodesCurrLevel = tree.getNodeByK(k);
			
			while(nodesCurrLevel.hasNext()){
				nodePar = (RSNode) nodesCurrLevel.next();
				countPar = tree.getCount(nodePar);
				coePar = 1.0 / tree.getVar(nodePar);
				//System.out.println(nodePar.getKgram());
				//System.out.println(coePar + " " + countPar);
						
				children = tree.getChildren(nodePar);
				double countChildrenSum=0, childrenVarSum=0;
				
				boolean allPruned = true;
				for(int j=0; j<children.size(); j++){
					nodeChild = (RSNode)children.get(j);
					countChild = tree.getCount(nodeChild);
					countChildrenSum += countChild;
					if (countChild != 0){ //node is not pruned out
						allPruned = false;
						childrenVarSum += tree.getVar(nodeChild);
					}
				}
				
				if(!allPruned){ 
					coeChild = 1.0/childrenVarSum;
					newCountPar = (countPar * coePar + countChildrenSum * coeChild)/(coeChild + coePar);
					tree.setNodeCount(nodePar, newCountPar);
					tree.setNodeVar(nodePar, 1.0/(coePar + coeChild));
				}
			}			
		}
		//System.err.println("After bottom up...");
		//tree.getAllLevelCount();
		//tree.getAllLevelNum();
	}

	
	private void topdownRSTree(RSTree tree){
		//top down
		NodeTable modifiedNodes = new NodeTable(tree.getHeight());
		modifiedNodes.addNode(tree.getRoot(),tree.getCount(tree.getRoot()));
		

		Iterator<Node> nodesCurrLevel = tree.getNodes().getNodesByK(1);
		Node node;
		double count;
		while(nodesCurrLevel.hasNext()){
			node = nodesCurrLevel.next();
			count = tree.getCount(node);
			if(count>0){
				modifiedNodes.addNode(node, count);
			}
		}
		
		for(int level=tree.getHeight()-1; level>0; level--){
			int k = tree.getHeight()-level;

			nodesCurrLevel = modifiedNodes.getNodesByK(k);
			
			double countPar, countChild;
			Node nodePar, nodeChild;
			ArrayList<Node> children;
			
			while(nodesCurrLevel.hasNext()){
				nodePar = nodesCurrLevel.next();
				countPar = modifiedNodes.getCount(nodePar);  //only nodes >0 will be added to modifiedNodes

				if(!nodePar.isLeaf()){
					children = tree.getChildren(nodePar);
					double countChildrenSum = 0;	
					for(int j=0; j<children.size(); j++){
						countChildrenSum += tree.getCount(children.get(j));
					}
	
					if(countChildrenSum >0){ //its children are not pruned out
						double diffParent = 1.0*(countPar-countChildrenSum)/children.size();
	
						for(int j=0; j<children.size(); j++){
							nodeChild = children.get(j);
							countChild = tree.getCount(nodeChild);
							countChild = countChild + diffParent; 
							if(countChild > 0){ //this will end up children's counts greater than parent
								modifiedNodes.addNode(nodeChild, countChild);			
							}
							else{
								//System.out.println(countChild);
							}
						}
					}
				}
			}			
		}
		
		tree.setAllNode(modifiedNodes);

		//System.err.println("After top down...");
		//tree.getAllLevelNum();
		//tree.getAllLevelCount();

		tree.prefixConsistencyValidator();
	}

	
	/**
	 * compute threshold for a given node
	 * @param node
	 * @param currBudgetIndex: the pointer in the budget array, --> height of the subtree (exclude the root of subtree)
	 * @return threshold
	 */
	private double computeThreshold(RSNode node, int currBudgetIndex){
		int type = 0; //default: location
		if(node.getLastStr().endsWith("-2")){ //real/false start //TODO: not sure if set different threshold, as the support is quite poor here
			type = 1;
		}
		double leafNoise = leafNoiseBySubtreeHeight[type][maxKGram-currBudgetIndex];
		double threshold = Math.sqrt(leafNoise) - Math.log(1.0/delta) * (sensitivity/geoBudgetByGram[currBudgetIndex]); //additional term is to consider threshold for noisy count
		return threshold;
	}
	
	/**
	 * estimate the noise at leaf level, for computing pruning threshold
	 * @return
	 */
	private void estimateLeafNoise(RSTree tree){
		leafNoiseBySubtreeHeight = new double[2][maxKGram];
		double noisePerNode = 2.0 / Math.pow(getBudgetAtK(maxKGram),2); //the leaf use at least budget at maxKGram
		//for location type
		for(int i=0; i<maxKGram; i++){
			double leafNum = tree.leafNumOfLocationSubtree(i+1);
			leafNoiseBySubtreeHeight[0][i]=leafNum * noisePerNode ;
			//System.err.println(leafNum + "," +leafNoiseBySubtreeHeight[0][i]);
		}
		//for start type
		for(int i=0; i<maxKGram; i++){
			double leafNum = tree.leafNumOfStartSubtree(i+1);
			leafNoiseBySubtreeHeight[1][i]= leafNum * noisePerNode;
			//System.err.println(leafNum + "," +leafNoiseBySubtreeHeight[1][i]);
		}
	}
	
	
	
	private double leftBudget(int currK){
		//include current budget
		double leftBudget = 0;
		for(int i=currK; i<=maxKGram; i++){
			leftBudget += getBudgetAtK(i); //index of geoBudgetByGram miss k by 1
		}
		return leftBudget;
	}

	
	private void setGeometricEps(double budget, int height){
		//System.err.println(height);
		geoBudgetByGram = new double[height]; 
		double total=0;

		double power1 = 1.0/3.0 * (height);
		double power2 = 1.0/3.0;
		
		double epsBase = budget * (Math.pow(2, power2)-1)/(Math.pow(2,power1)-1);
		for(int gram=0; gram <height; gram++){
			geoBudgetByGram[gram] = epsBase * Math.pow(2, power2*gram);
			total = total + geoBudgetByGram[gram];
			
		}
		//System.err.println("Total epsilon budget is " + total);
	}

	
	private double getBudgetAtK(int k){
		//TODO: assertion check here
		return geoBudgetByGram[k-1];
	}

	
}
