package dpt.sharedobjects.forest;

/**
 * Replace int count attribute in NodeTable
 * @author xihe
 *
 */

public class NodeAttributes {
	private double count;
	private int budgetIndex; //the gram index in geoBudgetByGram
	private double var; //the variance of this node's noisy count
	private boolean isLeaf; //for NodeTable to use
	
	public NodeAttributes(double count) {
		this.count = count;
		this.var  = -1; //unset values yet
	}
	
	public NodeAttributes(double count, int budgetIndex, double var){
		this.count = count;
		this.budgetIndex = budgetIndex;
		this.var = var;
	}
	
	public double getCount(){
		return count;
	}
	
	public void setCount(double count){
		this.count = count;
	}
	
	public int getBudgetIndex(){
		return budgetIndex;
	}
	
	public void setBudgetIndex(int index){
		this.budgetIndex = index;
	}
	
	public double getVar(){
		return this.var;
	}
	
	public void setVar(double var){
		this.var = var;
	}

	public boolean isLeaf(){
		return this.isLeaf;
	}
	
	public void setLeaf(boolean isLeaf){
		this.isLeaf = isLeaf;
	}
}
