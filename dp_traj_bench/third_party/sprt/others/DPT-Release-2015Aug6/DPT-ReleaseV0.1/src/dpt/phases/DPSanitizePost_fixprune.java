package dpt.phases;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;

import dpt.sharedobjects.forest.Forest;
import dpt.sharedobjects.forest.Node;
import dpt.sharedobjects.forest.NodeAttributes;
import dpt.sharedobjects.forest.NodeTable;
import dpt.sharedobjects.forest.RSNode;
import dpt.sharedobjects.forest.RSTree;
import dpt.sharedobjects.laplace.LaplaceGenerator;

public class DPSanitizePost_fixprune extends DPSanitizePost {
	double fixedThreshold = 0.0;
	LaplaceGenerator lapGen;
	int maxKGram;
	int sensitivity;
	int rssSize;
	double delta; //for pruning prob
	double[] geoBudgetByGram; // geometric budget for 1-gram to maxK-gram
	double[][] subtreeNoiseBySubtreeHeight; //used for pruning threshold computation: two rows: one for location, one for real/false start
	int nonzeroPruneout;
	int zeroPruneout;
	
	public DPSanitizePost_fixprune(double fixedThreshold){
		//System.out.println("geometric fix pruning");
		this.lapGen = new LaplaceGenerator();	
		this.fixedThreshold = fixedThreshold;
	}

	/**
	 * add geometric noise to forest
	 * @param forest
	 * @param totalBudget
	 * @param sensAtLeaves: 1
	 */
	public Forest addNoise(Forest forest, double totalBudget, int sensAtLeaves){
		System.err.println("Add noise to forest");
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
	 * Bottom-up:
	 * averaging noises of parent and children to get smaller noise for parent: useful for geometric noises
	 * @param forest: this forest must be after noise adding,with info on lambda for each node
	 * @return
	 */
	public Forest postParent(Forest forest){ 
		System.err.println("Add noise to forest");
		for(int i=0; i<rssSize; i++){
			//System.err.println("tree "+i);
			postParentRSTree(forest.getRSTree(i));
		}
		
		return forest;
	}


	/**
	 * Top-down:
	 * reach prefix consistency, turn -ve counts 0, without continuing its descendants
	 * @param forest: this forest is after postParent step
	 */
	public Forest nonnegative(Forest forest){
		for(int i=0; i<rssSize; i++){
			//System.err.println("tree "+i);
			//nonnegativeRSTree(forest.getRSTree(i));
			topdownRSTree(forest.getRSTree(i));
		}
		return pruneForest(forest);
	}
	
	
	public Forest pruneForest(Forest forest){
		//figure out, which rss needs to be pruned out
		//boolean[] pruneTree = new boolean[rssSize];
		
		HashSet<Integer> prunedIds = new HashSet<Integer>();
		
		for(int i=0; i<rssSize; i++){
			if(pruneTree(forest.getRSTree(i))){
				prunedIds.add(i);
			}
		}
		
		//prune out nodes with transitions to non-existing reference systems
		for(int i=0; i<rssSize; i++){
			if(prunedIds.contains(i)){ 
				forest.getRSTree(i).clearTree(); //remove all nodes in this tree
			}else{
				pruneTreeTransitions(forest.getRSTree(i),prunedIds);
			}
		}
		return forest;
	}
	
	private boolean pruneTree(RSTree tree){
		Iterator<Node> nodesByK;
		
		for(int k=1; k<=tree.getHeight(); k++){
			nodesByK = tree.getNodes().getNodesByK(k);
			int nonZeroNodesNum = 0;
			int nonZeroNodesCount = 0;
			double count = 0;
			Node node;
			while(nodesByK.hasNext()){
				node = nodesByK.next();
				count = tree.getCount(node);
				if(count >0){
					nonZeroNodesNum++;
					nonZeroNodesCount += count;
				}
			}
			if(nonZeroNodesNum <10 || nonZeroNodesCount < 100){
				//TODO: update the threshold to prune 
				//System.err.println("Prune out tree " + tree.getRsId());
				return true;
			}
			
		}		
		return false;
	}
	
	private void pruneTreeTransitions(RSTree tree, HashSet<Integer> pruneIds){
		Iterator<Node> nodesByK;
		int currRsId = tree.getRsId(),nodeRs;
		
		for(int k=1; k<=tree.getHeight(); k++){
			nodesByK = tree.getNodes().getNodesByK(k);
			RSNode node;
			while(nodesByK.hasNext()){
				node = (RSNode)nodesByK.next();
				nodeRs = node.getTransitionType() + currRsId;
				if(pruneIds.contains(nodeRs)){
					tree.setNodeCount(node, 0);
				}
			}			
		}		
	}
	
	
	/**
	 * add noise to the tree
	 * @param tree
	 * @param totalBudget
	 * @param sensAtLeaves: 1
	 */
	private void addNoiseRSTree(RSTree tree, double totalBudget, int sensAtLeaves){
		NodeTable modifiedNodes = new NodeTable(tree.getHeight());
			
		//step 1: add root (empty) to modifiedNodes, not using its counts for sampling or evaluation
		RSNode root = (RSNode)tree.getRoot();
		modifiedNodes.addNode(root, tree.getCount(root));
		modifiedNodes.setBudgetIndex(root, 0);
		
		//step 2: add noise to 1-gram to height-gram
		for(int k=0; k<tree.getHeight();k++){
			//step 2.2 get a list of parents (either root or noisy parent)
			Iterator<Node> nodesByK = modifiedNodes.getNodesByK(k); 
			nonzeroPruneout=0;
			zeroPruneout = 0;
			
			while(nodesByK.hasNext()){
				//a parent node
				RSNode currNode = (RSNode)nodesByK.next();
				int parBudgetIndex = modifiedNodes.getBudgetIndex(currNode);

				/**
				 * 3 cases:
				 * case 1: currNode is a leaf, do nothing not expanding any more
				 * case 2: currNode is *ab, where * is true/false start, 
				 * 		   we add noise to it and find its suffix children **ab, and average their children's noisy count
				 * case 3: currNode is **a, do nothing as its noisy count is added because of *a
				 * case 4: currNode is abc, (no starting symbol), do it as a normal way.
				 * case 5: just *** root node, just adding noisy counts, keep its noisy count, not pruning here
				 */
				
				//TODO: 
				if(currNode.isLeaf()){
					//case 1: do nothing, not expanding
				}else{
					int startSymbolNum = currNode.getStartNo();
					if(startSymbolNum == 1 && startSymbolNum < currNode.getK()){
						//case 2: *ab						
					}else if(startSymbolNum >1){
						//case 3: **a: do nothing, as its count either pruned out, or added already
					}else if(startSymbolNum == 0){
						//case 4: currNode is abc
					}else {
						//case 5: curr node is *, **, ***, ...
					}
				}
				
				
				if(!currNode.isLeaf()){
					//get children of this parent
					ArrayList<Node> children = tree.getChildren(currNode);					
					for(int j=0; j< children.size(); j++){
						RSNode childNode = (RSNode)children.get(j);
						double trueCount = tree.getCount(childNode);
						NodeAttributes attr = addNoiseNode(childNode, parBudgetIndex, trueCount) ;
						if(attr!=null){ //change to assertion
							modifiedNodes.addNode(childNode, attr.getCount()); //noisy count
							modifiedNodes.setBudgetIndex(childNode, attr.getBudgetIndex()); //budget index used for the noisy count
							modifiedNodes.setVar(childNode, attr.getVar()); //variance of the noisy count
						}
					}
				} else{
					//subtree has been pruned out: doing nothing here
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
		if (!node.isLeaf() && currBudgetIndex < maxKGram){
			budget = getBudgetAtK(currBudgetIndex); // assert parBudgetIndex <= maxK
			lambda = sensitivity/budget;
			noisyCount =  trueCount + lapGen.generateNoise(lambda);
			threshold = computeThreshold(node, currBudgetIndex);
			if(noisyCount > threshold){
				return new NodeAttributes(noisyCount, currBudgetIndex, 2.0*Math.pow(lambda,2)); 
				//third attribute is the variance of the noise used for post-processing				
			} 
		}
		//prune out all its descendants
		node.setLeaf(true);
		if(trueCount>0){
			nonzeroPruneout++;
		}else{
			zeroPruneout++;
		}
		if(node.isLeaf() ||currBudgetIndex == maxKGram){ //all maxKGram has been set to be leaf
			//use all remaining budget to compute the noisy count of the leaf node
			budget = leftBudget(currBudgetIndex);
			lambda = sensitivity/budget;
			noisyCount = trueCount + lapGen.generateNoise(lambda);
			return new NodeAttributes(noisyCount, currBudgetIndex, 2.0*Math.pow(lambda,2));			
			//currBudgetIndex is used for computing the budget of its children
		}
		
		return null;
	}


	/**
	 * averaging noises of parent and children to get smaller noise for parent: useful for geometric noises
	 * @param tree
	 */
	private void postParentRSTree(RSTree tree){
		//System.err.println("Before bottom up...");
		//tree.getAllLevelCount();
		//tree.getAllLevelNum();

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

		//tree.prefixConsistencyValidator();
	}
	
	
	/**
	 * compute threshold for a given node
	 * @param node
	 * @param currBudgetIndex: the pointer in the budget array, --> height of the subtree (exclude the root of subtree)
	 * @return threshold
	 */
	private double computeThreshold(RSNode node, int currBudgetIndex){
		return this.fixedThreshold;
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
