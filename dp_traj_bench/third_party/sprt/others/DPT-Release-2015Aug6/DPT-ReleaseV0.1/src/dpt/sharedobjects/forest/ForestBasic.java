package dpt.sharedobjects.forest;

import dpt.sharedobjects.RSS;

public class ForestBasic extends Forest {
	RSTreeBasic tree;
	
	public ForestBasic(RSS rss, int[] height){
		super();
		super.rss = rss;
		if(rss.getSize()>1){
			System.err.println("more than 1 tree");
		}
		super.trees = new RSTreeBasic[1];
		trees[0] = new RSTreeBasic(height[0],rss.getRSbyID(0),0, 1);
		tree = (RSTreeBasic) trees[0];
			
	}
	
	public RSTreeBasic getRSTree(){
		return tree;
	}

	public RSTreeBasic getRSTree(int rsID){
		if(rsID>1){
			System.err.println("rsId out of bound for basic forest " + rsID);
			return null;
		}
		return tree;
	}
	
	public RSS getRSS(){
		return rss;
	}
	
	
	public boolean validForestPrefixConsistency(){
		boolean isValid = true;
		
		if(!tree.prefixConsistencyValidator()){
				System.err.println("Tree is not prefix consistent.");
				isValid = false;
		}else{
				System.err.println("Tree is prefix consistent.");
		}
		return isValid;
	}
	
	public void normalizeChildren(){
		tree.normalizeChildren();
	}

}
