package dpt.sharedobjects.forest;

import dpt.sharedobjects.RSS;

public class Forest {
	RSS rss;
	RSTree[] trees; 
	
	public Forest(){}

	public Forest(RSS rss, int[] height){
		this.rss = rss;
		trees = new RSTree[rss.getSize()];
		for(int i=0; i<trees.length; i++){
			trees[i] = new RSTree(height[i],rss.getRSbyID(i),i, rss.getSize());
		}		
	}
	
	public RSTree getRSTree(int rsId){
		if(rsId>=0 && rsId < rss.getSize()){
			return trees[rsId];
		}
		return null;
	}
	
	public RSS getRSS(){
		return rss;
	}
	
	
	public boolean validForestPrefixConsistency(){
		boolean isValid = true;
		for(int i=0; i<trees.length; i++){
			if(!trees[i].prefixConsistencyValidator()){
				System.err.println("Tree "+i+" is not prefix consistent.");
				isValid = false;
			}else{
				System.err.println("Tree "+i+" is prefix consistent.");
			}
		}
		return isValid;
	}
	
	public void normalizeChildren(){
		for(int i=0; i<trees.length; i++){
			trees[i].normalizeChildren();
		}
	}
	
	//TODO add more funtions for getting/setting functions
	
	
	
}
