/**
 * efficient in space storage
 */
package dpt.sharedobjects.forest;

import java.util.ArrayList;

import dpt.sharedobjects.GridRS;
import dpt.sharedobjects.Neighbor;
import dpt.sharedobjects.RS;
import dpt.sharedobjects.tracedb.rs.RSEvent_FalseStart;
import dpt.sharedobjects.tracedb.rs.RSEvent_RealStop;
import dpt.sharedobjects.tracedb.rs.RSEvent_RealStart;
import dpt.sharedobjects.tracedb.rs.RSLocation;


public class RSTree extends Tree{
	RS rs;
	int rsId;
	int rssSize;
	
	String realStartStr = (new RSEvent_RealStart()).toString();
	String falseStartStr = (new RSEvent_FalseStart()).toString();
	String realStopStr = (new RSEvent_RealStop()).toString();
	RSNode realStart = new RSNode(1,realStartStr+";",0);
	RSNode falseStart = new RSNode(1,falseStartStr+";",0);
	
	ArrayList<String> allLocsStr;
	RSTreeSuffixParent suffixParents = new RSTreeSuffixParent();
	
	public RSTree(int height, RS rs, int rsId, int rssSize) {
		super(height);
		root = new RSNode(0,"",0);
		nodes.addNode(root, 0);
		this.rs = rs;
		this.allLocsStr = rs.getAllLocationsStr();
		
		this.rsId = rsId;
		this.rssSize = rssSize;
	}
	
	@Override
	public Node getParent(Node currNode) {
		int k = currNode.getK();
		if(k>1){
			return new RSNode(currNode.getK()-1, currNode.getPrefixStr(), 0);
		} else if(k==1){
			return getRoot();
		}
		return null;
	}
	
	public int getRsId(){
		return rsId;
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
		}else if(k==0){
			for(int i=0; i<allLocsStr.size(); i++){
				childStr = allLocsStr.get(i)+";";
				RSNode child = new RSNode(1,childStr,0);
				children.add(child);
			}
			//add real startingNode
			realStart.setStartNo(1); //only 1 start symbol at front
			children.add(realStart);
			//add false startingNode;
			falseStart.setStartNo(1); //only 1 start symbol at front
			children.add(falseStart);
			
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
						
		}else if(currNode.getLastStr().equals(falseStartStr)){
			for(int i=0; i<allLocsStr.size(); i++){
				childStr = currNode.getKgram()+allLocsStr.get(i)+";";
				RSNode child = new RSNode(currNode.getK()+1,childStr,0);
				child.setStartNo(currNode.getK());
				if(child.getK() == height){
					child.setLeaf(true);
				}
				children.add(child);
			}
			//add false startingNode
			childStr = currNode.getKgram() + falseStartStr+";";
			RSNode start = new RSNode(currNode.getK()+1, childStr,0);
			if(start.getK() == height){
				start.setLeaf(true);
			}
			start.setStartNo(currNode.getK()+1); //the currNode is all start symbol
			children.add(start);			
			
		}else if(k<height){
			String lastStr = currNode.getLastStr();	
			int startNo = ((RSNode)currNode).getStartNo();
			if((!lastStr.equals(realStopStr)) && ((((RSNode) currNode).getTransitionType())==0)){				
				//not stop sign and not node jumping to other reference system
				//ArrayList<RSLocation> neighbors = rs.getNeighborLocation(new RSLocation(lastStr));
				Neighbor neighbors = rs.getNeighbor(new RSLocation(lastStr));
				
				for(int i=0; i<neighbors.size(); i++){
					childStr = currNode.getKgram() + neighbors.getLocation(i).toString()+";";
					RSNode child = new RSNode(k+1,childStr,0);
					if(child.getK() == height){
						child.setLeaf(true);
					}
					child.setStartNo(startNo);
					child.setDirection(neighbors.getDirection(i));
					children.add(child);
				}

				//add real stop
				childStr = currNode.getKgram() + realStopStr+";";
				RSNode stop = new RSNode(k+1,childStr,0);
				stop.setLeaf(true);
				stop.setStartNo(startNo);
				children.add(stop); 

				//add speed changes to other reference systems
				for(int i=0; i<rssSize;i++){
					if(i!=rsId){
						childStr = currNode.getKgram() + currNode.getLastStr()+";";
						RSNode speedNode = new RSNode(k+1,childStr,i-rsId); 
						speedNode.setLeaf(true);
						speedNode.setStartNo(startNo);
						children.add(speedNode);
					}
				}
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
			return ((GridRS)rs).getAveNeighborNum()+rssSize; //realStop, + other reference systems	
		}
	}	
	
	//height excluding root node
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
		//System.err.println("1gram");
		//obtain valid 1-gram children node
		
		/*
		if(currNode.getK()!=1){
			System.out.println("not 1 gram");
			return null;
		}
				
		if(currNode.getTransitionType()!=0){
			System.err.println("not right transition");
		}
		
		String lastStr = currNode.getLastStr();	
		if(lastStr.endsWith("-2")){
			System.err.println("stopping symbol");
		}
		*/
		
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
	
}
