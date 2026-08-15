package dpt.sharedobjects.forest;
import java.util.*;


public class NodeTable {
	
	ArrayList<Hashtable<Node,NodeAttributes>> nodes;
	//Hashtable<Node,Double> nodes;
	int maxNodeSize;
	//int minNodeSize = 0;
	
	public NodeTable(int maxNodeSize){
		nodes = new ArrayList<Hashtable<Node,NodeAttributes>>(maxNodeSize+1);
		for(int k=0;k<=maxNodeSize;k++){
			nodes.add (new Hashtable<Node,NodeAttributes>());
		}
		this.maxNodeSize = maxNodeSize;
	}
	
	
	public int getMaxNodeSize(){
		return this.maxNodeSize;
	}

	
	public double getCount(Node node){
		int nodeK = node.getK();
		
		if(nodes.get(nodeK).containsKey(node)){
			double count = (double)nodes.get(nodeK).get(node).getCount(); 
			return count;
		}else{
			return 0;
		}
	}

	public int getBudgetIndex(Node node){
		int nodeK = node.getK();
		
		if(nodes.get(nodeK).containsKey(node)){
			int budgetIndex = nodes.get(nodeK).get(node).getBudgetIndex(); 
			return budgetIndex;
		}else{
			return -1;
		}
	}
	
	public double getVar(Node node){
		int nodeK = node.getK();
		
		if(nodes.get(nodeK).containsKey(node)){
			double var = (double)nodes.get(nodeK).get(node).getVar(); 
			return var;
		}else{
			return -1;
		}
	}
	
	public NodeAttributes getAttr(Node node){
		int nodeK = node.getK();
		
		if(nodes.get(nodeK).containsKey(node)){
			return nodes.get(nodeK).get(node);
		}else{
			return null;
		}
	}
	
	public boolean isLeaf(Node node){
		int nodeK = node.getK();
		
		if(nodes.get(nodeK).containsKey(node)){
			return nodes.get(nodeK).get(node).isLeaf();
		}else{
			return false;
		}		
	}
	
	
	public ArrayList<Node> getAllNodes(){
		ArrayList<Node> allNodes = new ArrayList<Node>();
		for(int i=0; i<maxNodeSize; i++){
			Iterator<Node> it = nodes.get(i).keySet().iterator();
			while(it.hasNext()){
				allNodes.add(it.next());		
			}				
		}
		return allNodes;
	}
	
	/*
	public ArrayList<Node> getNodesByK(int k){
		ArrayList<Node> nodesAtLevel = new ArrayList<Node>();
		Iterator<Node> it = nodes.get(k).keySet().iterator();
		while(it.hasNext()){
			Node item = it.next();
			nodesAtLevel.add(item);
		}	
		return nodesAtLevel;	
	}
	*/
	
	public Iterator<Node> getNodesByK(int k){
		
		if(k<=maxNodeSize){
			Iterator<Node> it = nodes.get(k).keySet().iterator();
			return it;	
		}else{
			return null;
		}
	}
	
	
	public int getNodesSize(int k){
		return nodes.get(k).size();
	}
	
	public boolean hasNode(Node node){
		int k=node.getK();
		if(nodes.get(k).containsKey(node)){
			return true;
		}else{
			return false;
		}
	}
		
	public double computeRootCount(){
		//TODO
		return 0;
	}
	
	public void increaseCount(Node node, double inc){
		double count=0;
		int k=node.getK();
		
		if(nodes.get(k).containsKey(node)){			
			count = (double)nodes.get(k).get(node).getCount() +inc;
			nodes.get(k).get(node).setCount(count);
		}else{
			addNode(node,inc);			
		}
	}
	
	public void setCount(Node node, double count){
		int k=node.getK();
		if(nodes.get(k).containsKey(node)){
			nodes.get(k).get(node).setCount(count);
		} else{
			// TODO 
			// so far we did not ignore those counts
			addNode(node,count);
		}
	}
	
	public void setBudgetIndex(Node node, int index){
		int k=node.getK();
		if(nodes.get(k).containsKey(node)){
			nodes.get(k).get(node).setBudgetIndex(index);
		} else{
			// TODO 
			// so far we did not ignore those counts
			System.err.println("node is not in the tree, how to set budget index?");
		}
	}
	
	public void setVar(Node node, double var){
		int k=node.getK();
		if(nodes.get(k).containsKey(node)){
			nodes.get(k).get(node).setVar(var);
		} else{
			// TODO 
			// so far we did not ignore those counts
			System.err.println("node is not in the tree, how to set var?");
		}
	}
	
	public void setLeaf(Node node, boolean isLeaf){
		int k=node.getK();
		node.setLeaf(isLeaf); //node itself is recorded as a leaf, and in a table is recorded as a leaf
		if(nodes.get(k).containsKey(node)){
			nodes.get(k).get(node).setLeaf(isLeaf);
			
		} else{
			// TODO 
			// so far we did not ignore those counts
			System.err.println("node is not in the tree, how to set leaf?");
		}
	}
	
	public void addNode(Node node, double count){
		int k=node.getK();
		if(node.getK()==maxNodeSize){
			node.setLeaf(true);
		}
		nodes.get(k).put(node,new NodeAttributes(count));
	}

	public void removeNode(Node node){
		nodes.remove(node);
	}
}
