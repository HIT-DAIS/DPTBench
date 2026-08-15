/**
 * simple basic RSTree, for each non-root node, it has full fanout
 * full fanout includes: all locations + true stop
 * only one RSTree involves for the whole forest, no requirement of forest)
 */
package dpt.sharedobjects.forest;

import java.util.ArrayList;
import dpt.sharedobjects.RS;


public class RSTreeBasic extends RSTree{
	public RSTreeBasic(int height, RS rs, int rsId, int rssSize) {
		super(height, rs, rsId, rssSize);
	}
	
	// include false start, false stop(transition to other reference system)
	@Override
	public ArrayList<Node> getChildren(Node currNode) {
		currNode = (RSNode)currNode;
		
		ArrayList<Node> children = new ArrayList<Node>();
		int k = currNode.getK();
		String childStr;
		
		if(k==height){
			currNode.setLeaf(true);
			return children; //no children
		}else if(k==0){ //children for root
			for(int i=0; i<allLocsStr.size(); i++){
				childStr = allLocsStr.get(i)+";";
				RSNode child = new RSNode(1,childStr,0);
				children.add(child);
			}
			//add real startingNode
			realStart.setStartNo(1); //only 1 start symbol at front
			children.add(realStart);
			
		} else if(currNode.getLastStr().equals(realStartStr)){
			for(int i=0; i<allLocsStr.size(); i++){
				childStr = currNode.getKgram()+allLocsStr.get(i)+";";
				RSNode child = new RSNode(currNode.getK()+1,childStr,0);
				if(child.getK() == height){
					child.setLeaf(true);
				}
				child.setStartNo(currNode.getK());
				children.add(child);
			}
			//add real startingNode
			childStr = currNode.getKgram() + realStartStr+";";
			RSNode start = new RSNode(currNode.getK()+1, childStr,0);
			if(start.getK() == height){
				start.setLeaf(true);
			}
			start.setStartNo(currNode.getK()+1); //the currNode is all start symbol
			children.add(start);
						
		}else if(k<height){
			String lastStr = currNode.getLastStr();	
			int startNo = ((RSNode)currNode).getStartNo();
			if(!lastStr.equals(realStopStr)){				
				//not stop sign (and not node jumping to other reference system)
				//all locations as the children				
				for(int i=0; i<allLocsStr.size(); i++){
					childStr = currNode.getKgram() + allLocsStr.get(i)+";";
					RSNode child = new RSNode(k+1,childStr,0);
					if(child.getK() == height){
						child.setLeaf(true);
					}
					child.setStartNo(startNo);
					children.add(child);
				}

				//add real stop
				childStr = currNode.getKgram() + realStopStr+";";
				RSNode stop = new RSNode(k+1,childStr,0);
				stop.setLeaf(true);
				stop.setStartNo(startNo);
				children.add(stop); 
				
				return children;
			}
		}
		return children;
	}
	
	public int getFanoutbyK(int k){
		//TODO: not 100% accurate
		if(k==0){
			return rs.getSize()+2; //all locations + realStart + falseStart
		}else if(k==getHeight()){
			return 1; //at leaf level, no children
		}else{
			return rs.getSize()+1; //realStop, + other reference systems	
		}
	}	

	/*
	//height excluding root node
	//functions initially used for pruning calculations
	public int leafNumOfLocationSubtreeEstimate(int height){
		if(height==0){
			return 1;
		}
		int neighborSize = ((GridRS)rs).getAveNeighborNum();
		return leafNumOfLocationSubtree(height-1) * neighborSize;
		//return (int)Math.pow(neighborSize, height-1) * (neighborSize+rssSize);
	}

		
	public int leafNumOfLocationSubtree(int height){
		if(height==0){
			return 1;
		}
		int neighborSize = ((GridRS)rs).getAveNeighborNum();
		return leafNumOfLocationSubtree(height-1) * neighborSize + rssSize;
		//return (int)Math.pow(neighborSize, height-1) * (neighborSize+rssSize);
	}

	
	
	public int leafNumOfStartSubtree(int height){
		if(height==0){
			return 1;
		}
		return rs.getSize() * leafNumOfLocationSubtree(height-1) + leafNumOfStartSubtree(height-1);
		
	}
    public void setSuffixParent(RSNode child, RSNode parent){
        suffixParents.setSuffixParent(child, parent);
    }

	public RSNode getSuffixParent(RSNode child){
	        return suffixParents.getSuffixParent(child);
	}

	public ArrayList<RSNode> get1gramNeighbor(RSNode currNode){		
		//check lastStr is not end 
		Neighbor neighbors = rs.getNeighbor(new RSLocation(currNode.getLastStr()));
		ArrayList<RSNode> children = new ArrayList<RSNode>();
		
		String childStr;
		for(int i=0; i<neighbors.size(); i++){
			childStr = neighbors.getLocation(i).toString()+";";
			RSNode child = new RSNode(1,childStr,0);
			child.setDirection(neighbors.getDirection(i));
			children.add(child);
		}
		
		return children;
	}

	*/
}
