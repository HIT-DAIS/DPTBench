package dpt.sharedobjects.forest;

import java.util.Hashtable;


/**
 * Keep track of valid suffixParent whose children are not pruned out.
 * @author xihe
 *
 */
public class RSTreeSuffixParent {

	Hashtable<RSNode, RSNode> suffixParents;
	
	public RSTreeSuffixParent(){
		suffixParents = new Hashtable<RSNode, RSNode>();
	}
	
	public void setSuffixParent(RSNode child, RSNode parent){
		suffixParents.put(child, parent);
	}
	
	public RSNode getSuffixParent(RSNode child){
		return suffixParents.get(child);
	}
	
	
}
