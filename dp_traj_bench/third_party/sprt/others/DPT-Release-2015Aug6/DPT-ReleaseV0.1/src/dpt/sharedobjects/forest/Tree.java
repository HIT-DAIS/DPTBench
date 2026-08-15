package dpt.sharedobjects.forest;
import java.util.*;

public abstract class Tree {
	NodeTable nodes;
	Node root;
	int height;
	
	public Tree(int height){
		this.height = height;
		nodes = new NodeTable(height);
	}
	
	public int getHeight(){
		return this.height;
	}
	
	public Node getRoot(){
		return this.root;
	}
	
	public NodeTable getNodes(){
		return this.nodes;
	}
	
	public void setHeight(int height){
		this.height=height;
	}
	
	public void setRoot(Node root){
		this.root = root;
	}

	//common get functions
	public double getCount(Node node){
		return nodes.getCount(node);
	}

	public Iterator<Node> getNodeByK(int k){
		return nodes.getNodesByK(k);
	}
	
	public int getNodeSizeByK(int k){
		return nodes.getNodesSize(k);
	}
	
	public void getTotalCountOfNodeByK(int k){
		double sum=0;
		Iterator<Node> nodesIt= getNodeByK(k);
		while(nodesIt.hasNext()){
			sum += this.getCount(nodesIt.next());
		}
		System.err.println(k+":"+sum);
	}
	
	public void getAllLevelCount(){
		for(int k=0; k<=this.getHeight();k++){
			this.getTotalCountOfNodeByK(k);
		}
	}
	
	public void getAllLevelNum(){
		for(int k=0; k<=this.getHeight();k++){
			System.err.println(k+":"+nodes.getNodesSize(k));
		}
	}

	public int getBudgetIndex(Node node){
		return nodes.getBudgetIndex(node);
	}
	
	public double getVar(Node node){
		return nodes.getVar(node);
	}

	public boolean isLeaf(Node node){
		return nodes.isLeaf(node);
	}
	
	//common set functions
	public void addNode(Node node, double count) {
		nodes.addNode(node, count);
	}

	public void setNodeCount(Node node, double count) {
		nodes.setCount( node, count);
	}
	
	public void setNodeBudgetIndex(Node node, int index){
		nodes.setBudgetIndex(node, index);
	}
	
	public void setNodeVar(Node node, double var){
		nodes.setVar(node, var);
	}
	
	public void setLeaf(Node node, boolean isLeaf){
		nodes.setLeaf(node, isLeaf);
	}
	
	public void increaseNodeCount(Node node, double inc){
		nodes.increaseCount(node, inc);
	}

	public void increaseRootCount(double inc){
		double count = nodes.getCount(root)+inc;
		nodes.setCount(root, count);
	}
	
	public void removeNode(Node node){
		nodes.removeNode(node);
	}
	
	public void removeAllNode(){
		nodes = new NodeTable(height);;
	}
	
	public void setAllNode(NodeTable newNodes){
		nodes = newNodes;
	}
	
	public void removeSubtree(Node node){
		ArrayList<Node> children;
		ArrayList<Node> removeList = new ArrayList<Node>();
		removeList.add(node);

		while(removeList.size()>0){
			Node currNode = removeList.get(0);
			if(currNode.getK()<getHeight()){
				//add children to removeList
				children = getChildren(node);
				for(int i=0; i<children.size();i++){
					removeList.add(children.get(i));
				}
			}
			removeList.remove(0);
		}
		
	}
	
	
	public void normalizeChildren(){
		//here assume all counts are nonnegative,
		//otherwise, automatically turn it into 0;
		
		Node child;
		double childCount;
		double childrenSum;	
		
		this.setNodeCount(root, 1);
		System.err.println("Size of nodes at level 0 to k-1");
		for(int k=0; k<height; k++){
			System.err.println(k+","+this.getNodeSizeByK(k));
			
			Iterator<Node> nodesIt = this.getNodeByK(k);
			while(nodesIt.hasNext()){
				Node node = nodesIt.next();
				//System.err.println(node.getKgram());
				ArrayList<Node> children = this.getChildren(node);
				childrenSum = 0;
				
				for(int j=0; j<children.size(); j++){
					child = children.get(j);
					childCount = this.getCount(child);
					if(childCount>0){
						childrenSum += childCount;
					} else{
						this.removeNode(child);
					}
				}
				
				if(childrenSum >0) {
					for(int j=0; j<children.size(); j++){
						child = children.get(j);
						childCount = this.getCount(child);
						this.setNodeCount(child, childCount/childrenSum);
					}
				}else if(childrenSum<0){
					System.err.println("children sum is error, cannot be normalized yet");
					k=height;
					break;
				}
				
			}
			
			
		}
	}
	
	public void clearTree(){
		nodes = new NodeTable(height);
	}
	
	public boolean prefixConsistencyValidator(){
		for(int k=0; k<height;k++){
			Iterator<Node> nodesKgram = nodes.getNodesByK(k);
			
			while(nodesKgram.hasNext()){
				Node currNode = nodesKgram.next();
				double currCount = nodes.getCount(currNode);
				ArrayList<Node> children = getChildren(currNode);
				if( (children!=null && children.size()>0) || !currNode.isLeaf()){ //not leaf node
					double countSum = 0;
					
					for(int j=0; j<children.size(); j++){
						Node child = children.get(j);
						double tempCount = nodes.getCount(child);
						if(tempCount!=0){
							countSum = countSum + tempCount;							
						}
					}

					if(Math.abs(currCount-countSum)>Math.pow(1, 1) && (countSum>0)){
						
						System.err.println(currNode.getKgram());
						System.err.println(currCount+","+countSum+" at "+ k);
						
						/*
						for(int j=0; j<children.size(); j++){
							Node child = children.get(j);
							double tempCount = nodes.getCount(child);
							System.err.println(child.getKgram() +":"+nodes.getCount(child));
							if(tempCount>0){
								countSum = countSum + tempCount;							
							}
						}
						*/
						
						return false;
					} else{
						//System.err.println("node is "+currNode.getKgram());
						//System.err.println("yess");
					}
				}
			}
		}
		//this.getAllLevelCount();
		return true;
	}
	
	//two types of tree: RSTree, RSSTree

	//abstract get functions
	abstract public Node getParent(Node currNode);
	abstract public ArrayList<Node> getChildren(Node currNode);
	//abstract public Node[][] getChildrenBox(Node currNode);
	//abstract public boolean prefixConsistencyValidator();
	//abstract public ArrayList<Node> getNodeKgram(int k);
	//abstract public ArrayList<Node> getExistingChildren(Node currNode);
	
}
