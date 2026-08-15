package dpt.sharedfunctions;

import java.io.*;
import java.util.Properties;

public class Configure {
	String mainWorkingDir = "";

    Properties prop_evaluate = new Properties();

    public Configure(String mainWorkingDir){
    	try{
    		prop_evaluate.load(new FileInputStream("config.properties"));
    		this.mainWorkingDir = mainWorkingDir;
    	}catch (IOException ex) {
     		ex.printStackTrace();
        }
    }

    public Configure(String configFilename, String mainWorkingDir){
    	try{
    		prop_evaluate.load(new FileInputStream(configFilename));
    		this.mainWorkingDir = mainWorkingDir;
    	}catch (IOException ex) {
     		ex.printStackTrace();
        }
    }

    public Properties getProp(){
    	return prop_evaluate;
    }
    
    public String[] getRawDBFile(){
    	String dirName = getMainDir() + getRawDBDir();
    	File folder = new File(dirName);
    	File[] listOfFiles = folder.listFiles();
    	int fileNum = listOfFiles.length;
    	String[] filenames = new String[fileNum];
    	
    	for(int i=0; i<fileNum; i++){
        	String fileName = listOfFiles[i].getName();
    		filenames[i] = dirName+fileName;
    	}
    	return filenames;
    	
    }

    
	public String[] getStandRawDBFile(){
    	String dirName = getMainDir()+getStandardRawDBDir();
    	
       	int fileNum = getRawNumOfFiles();
    	String[] filenames = new String[fileNum];
    	
    	for(int i=0; i<fileNum; i++){
        	String fileName = dbFilename(i);
    		filenames[i] = dirName+fileName;
    	}
    	return filenames;
    }
	

    
    public String[] getOptRSDBFile(double[] optSpeedArr){

    	//String dirName = getMainDir()+getRSDBDir()+getSpeedArrStr()+"/";
    	String dirName = getMainDir()+getRSDBDir()+"RS"+convertSpeedArr(optSpeedArr)+"_";
    	
     	int fileNum = getRawNumOfFiles();
    	String[] filenames = new String[fileNum];
    	
    	for(int i=0; i<fileNum; i++){
        	String fileName = dbFilename(i);
    		filenames[i] = dirName+fileName;
    	}
    	return filenames;
    }

    

    
    public String[] getTrueForestDBFile(double[] speedArr, int height){
    	String dirName = getMainDir()+getForestDBDir()+ "true_RS"+convertSpeedArr(speedArr)+"_k"+height;
    	String[] filenames = new String[(speedArr.length)];
    	for(int i=0; i<speedArr.length; i++){
    		filenames[i] = dirName + treeFilename(":RSTree"+i+"("+speedArr[i]+")");    		
    	}
    	return filenames;
    }


    
    public String[] getPostForestDBFile(double[] speedArr, int height, double epsBudget){
    	String dirName = getMainDir()+getForestDBDir()+ "eps"+epsBudget+"_RS"+convertSpeedArr(speedArr)+"_k"+height;
    	String[] filenames = new String[(speedArr.length)];
    	for(int i=0; i<speedArr.length; i++){
    		filenames[i] = dirName + treeFilename(":RSTree"+i+"("+speedArr[i]+")");    		
    	}
    	return filenames;
    }
    
    
    public String[] getSynetheticDBFile_noisy(double[] speedArr, int height, double fullBudget, double incRatio, int windowSize){
    	String dirName = getMainDir()+getSyntheticDBDir_noisy()+ "eps"+fullBudget+"_RS"+convertSpeedArr(speedArr)+"_k"+height+"_inc"+incRatio+"_w"+windowSize+"_";
    	if(incRatio==1){
    		dirName = getMainDir()+getSyntheticDBDir_noisy()+ "eps"+fullBudget+"_RS"+convertSpeedArr(speedArr)+"_k"+height+"_nodir_";
    	}
       	int fileNum = getSynNumOfFiles();
    	String[] filenames = new String[fileNum];
    	
    	for(int i=0; i<fileNum; i++){
        	String fileName = dbFilename(i);
    		filenames[i] = dirName+fileName;
    	}
    	return filenames;
    }

    public double[] getFullHRSSpeedArr(){
    	//System.err.println("Speed for RS:");
    	String speedArrStr=prop_evaluate.getProperty("speedArr").trim();
    	String[] temp = speedArrStr.split(",");
    	double[] speedArr = new double[temp.length];
    	for(int i=0; i<temp.length;i++){
    		speedArr[i]=Double.parseDouble(temp[i]);
    		//System.err.println(i+":"+temp[i]);
    	}
    	return speedArr;
    }
       
    public String getFullHRSSpeedArrStr(){
    	return prop_evaluate.getProperty("speedArr").trim();
    }


    
    public double getMinX(){
    	return Double.parseDouble(prop_evaluate.getProperty("minX").trim());
    }
    
    public double getMaxX(){
    	return Double.parseDouble(prop_evaluate.getProperty("maxX").trim());
    }

    public double getMinY(){
    	return Double.parseDouble(prop_evaluate.getProperty("minY").trim());
    }

    public double getMaxY(){
    	return Double.parseDouble(prop_evaluate.getProperty("maxY").trim());
    }


    public int getSynPersonNum(){
    	return Integer.parseInt(prop_evaluate.getProperty("syn_personNum").trim());
    }
    
    public int getSynMaxTime(){
    	return Integer.parseInt(prop_evaluate.getProperty("syn_maxTime").trim());
    }
       
    public String getSynPersonNum_Str(){
    	return prop_evaluate.getProperty("syn_personNum").trim();
    }
    
    public String getSynMaxTime_Str(){
    	return prop_evaluate.getProperty("syn_maxTime").trim();
    }
    
    public String getSynSpeed(){
    	return prop_evaluate.getProperty("syn_speed").trim();
    }
    
    public int getRawNumOfFiles(){
    	return Integer.parseInt(prop_evaluate.getProperty("raw_fileNum").trim());
    }

    
    public int getSynNumOfFiles(){
    	return Integer.parseInt(prop_evaluate.getProperty("syn_fileNum").trim());
    }

    
    protected String getMainDir(){
    	return mainWorkingDir+"/"+prop_evaluate.getProperty("dataDir").trim();
    }
    
    protected String getRawDBDir(){
    	return prop_evaluate.getProperty("rawDBDir").trim();
    }
    
    protected String getStandardRawDBDir(){
    	return prop_evaluate.getProperty("standardRawDBDir").trim();
    }
    
    protected String getRSDBDir(){
    	return prop_evaluate.getProperty("rsDBDir").trim();
    }

        
    protected String getForestDBDir(){
    	return prop_evaluate.getProperty("forestDir").trim();
    }

    protected String dbFilename(int i) {
    	//return "oldenburg_"+personNum+"objects_"+maxTime+"time_"+speed + i +".dat";
    	//return getCity()+"_"+personNum+"objects_"+maxTime+"time_"+speed + i +".dat";
        return "trips"+i+".dat";
	}

    protected String treeFilename(String treeInfo){
    	//return "oldenburg_"+personNum+"objects_"+maxTime+"time_"+speed+treeInfo+".dat";
    	//return getCity()+"_"+personNum+"objects_"+maxTime+"time_"+speed+treeInfo+".dat";
    	return treeInfo+".dat";
    }


    
    protected String getSyntheticDBDir_noisy(){
    	return prop_evaluate.getProperty("syntheticDBDir").trim();
    }


	public String convertSpeedArr(double[] speedArr){
		String str = "";
		for(int i=0; i<speedArr.length-1; i++){
			str = str + speedArr[i]+",";
		}
		str = str + speedArr[speedArr.length-1];
		return str;
	}

}
