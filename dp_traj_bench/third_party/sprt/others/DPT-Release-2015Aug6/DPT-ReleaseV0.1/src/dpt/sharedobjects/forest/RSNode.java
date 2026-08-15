package dpt.sharedobjects.forest;

public class RSNode extends Node {
	private int transitionType; //0: staying same speed/rs; others: +1,2,...,-1,-2...
	private int direction;
	//private int budgetIndex; //the gram index in geoBudgetByGram
	//private double var; //the variance of this node's noisy count
	int startSymbolNo;
	
	public RSNode(int k, String kgram, int transitionType){
		super(k, kgram);
		this.transitionType = transitionType;
		this.direction = -1;  //only used for sampling direction purpose, not used for searching 
		//this.budgetIndex = k; 
		//this.var = 0;
		this.startSymbolNo = 0;
		
	}

	public int getTransitionType(){
		return this.transitionType;
	}
	
	public void setTransitionType(int type){
		this.transitionType=type;
	}

	public int getDirection(){
		return this.direction;
	}
	
	public void setDirection(int dir){
		this.direction = dir;
	}
	
	public int getStartNo(){
		return this.startSymbolNo;
	}
	
	public void setStartNo(int startSymbolNo){
		this.startSymbolNo = startSymbolNo;
	}
	/*
	public int getBudgetIndex(){
		return this.budgetIndex;
	}
	
	public void setBudgetIndex(int budgetIndex){
		this.budgetIndex = budgetIndex;
	}
	
	public double getVar(){
		return this.var;
	}
	
	public void setVar(double var){
		this.var = var;
	}
	*/
	
	@Override
	public int hashCode() {
		final int prime = 31;
		int result = super.hashCode();
		result = prime * result + transitionType;
		return result;
	}

	@Override
	public boolean equals(Object obj) {
		if (this == obj)
			return true;
		if (!super.equals(obj))
			return false;
		if (getClass() != obj.getClass())
			return false;
		RSNode other = (RSNode) obj;
		if (transitionType != other.transitionType)
			return false;
		return true;
	}
}
