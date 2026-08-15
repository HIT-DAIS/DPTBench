package dpt.sharedobjects.forest;

public class Node {
	// for the same reference system, so no need keep track of RS
	private String kgram;  //x1,y1,rs1;x2,y2,rs1; ..;xk,yk,rs1;
	private int k;
	private int lastIndex;
	private int firstIndex;
	private boolean isLeaf;
		
	public Node(int k, String kgram){
		this.k = k;
		this.kgram = kgram;
		if(k>1){
			firstIndex = kgram.indexOf(";");
			lastIndex = kgram.substring(0, kgram.length()-1).lastIndexOf(";");
		}else{
			firstIndex = -1;
			lastIndex=-1;
		}
		this.isLeaf = false; //by default
	}
	
	public int getK(){
		return k;
	}
	
	public String getKgram(){
		return kgram;
	}
	
	public boolean isLeaf(){
		return isLeaf;
	}

	public String getPrefixStr(){
		if(lastIndex>0){
			return getKgram().substring(0,lastIndex+1); //x,y,rs;x,y,rs;...;
		} else{
			return "";
		}
	}

	public String getLastStr(){
		if(lastIndex>0 || k==1){
			String lastStr = getKgram().substring(lastIndex+1,getKgram().length()-1); //x,y,rs(remove;)
			return lastStr;
		}else{
			return "";
		}
	}

	public String getSuffixStr(){
		if(firstIndex>0){
			return getKgram().substring(firstIndex+1, getKgram().length());
		}else{
			return "";
		}
	}
	
	public void setLeaf(boolean isLeaf){
		this.isLeaf = isLeaf;
	}
	
	@Override
	public int hashCode() {
		final int prime = 31;
		int result = 1;
		result = prime * result + k;
		result = prime * result + ((kgram == null) ? 0 : kgram.hashCode());
		result = prime * result + lastIndex;
		return result;
	}

	@Override
	public boolean equals(Object obj) {
		if (this == obj)
			return true;
		if (obj == null)
			return false;
		if (getClass() != obj.getClass())
			return false;
		Node other = (Node) obj;
		if (k != other.k)
			return false;
		if (kgram == null) {
			if (other.kgram != null)
				return false;
		} else if (!kgram.equals(other.kgram))
			return false;
		if (lastIndex != other.lastIndex)
			return false;
		return true;
	}

	
}
