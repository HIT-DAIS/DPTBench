
import dpt.phases.*;
import dpt.sharedfunctions.*;
import dpt.sharedobjects.*;
import dpt.sharedobjects.forest.Forest;
import dpt.sharedobjects.tracedb.TraceDatabase;


public class RunDPT {

	public static String mainWorkingDir;
	public static Configure conf;
	public static FileIO io;
	public static double totalBudget;
	public static double selectionBudget;
	public static double remainBudget;
	public static double[] optHRSSpeedArr;
	public static RSS optHRS;
	public static int optHeight;

	public static void main(String[] args) {

		/* 
		 * Read configuration file
		 * 1. directories for input trajectories (in lat-lon), intermediate output including HRS-based trajectories,
		 *    true prefix trees, noisy prefix trees, synthetic trajectories     
		 * 2. input trajectories information: number of files, spatial domain (min/max lat/lon coordinates)
		 * 3. synthetic trajectories information: number of samples
		 */
		mainWorkingDir = System.getProperty("user.dir"); 
		System.err.println("Working Directory = " + mainWorkingDir);
		String configureFilename = mainWorkingDir+"/DatasetConfigure.properties";
		System.out.println(">>> Setting configuration file: " + configureFilename);
		conf = new Configure(configureFilename, mainWorkingDir);
		io = new FileIO();
		
		
		/*
		 * INPUT FORMAT: 
		 * 4 string args, each arg are separated by ":" 
		 * args[0]: <total privacy budget>
		 * args[1]: <percentage budget for model selection> OR <speed array of given model>:<height of given model>
		 * args[2]: <sanitizationType>:<pruning parameter>   
		 * args[3]: "dir":<window multiplying factor>:<window size> or "nodir"
		 */

		if(args.length==1 && args[0].equals("standard")){
			System.err.println("Process trips into standard input");
			io.standardizeRawDB(conf.getRawDBFile(), conf.getStandRawDBFile());
			return;
		} else if(args.length!=4){
			System.err.println("Err: only "+args.length +" input arguments, insufficient input arguments Input format:\n"+ 
							 "4 string args, each arg are separated by \":\"\n"+ 
							 "args[0] (parameter for total budget): <total privacy budget>\n" +
							 "args[1] (parameters for private model selection): <percentage budget for model selection> OR <speed array of given model>:<height of given model>\n"+
							 "args[2] (parameters for prefix sanitization): <sanitizationType>:<pruning parameter> \n" +  
							 "args[3] (parameters for sampling): \"dir\":<window multiplying factor>:<window size> or \"nodir\"");
			
			 System.err.println("Example 1: \n "+
					 "2.0 \t 0.01 \t geometric_adaptiveprune:0.1 \t dir:1.20:15");
			 
			 System.err.println("Example 2: \n "+
					 "2.0 \t 800,1600:3	\t geometric_fixedprune:0.0 \t dir:1.20:15");
			 
			 System.err.println("Example 3: \n "+
					 "2.0 \t 800,1600:3 \t geometric_adaptiveprune:0.1 \t nodir");
			 
			 return;
		} 
		
		
		/* Arg[0]
		 * <total privacy budget>
		 */		
		totalBudget = Double.parseDouble(args[0].trim());
		System.out.println(">>> Setting total budget: "+totalBudget);		
		
		/* Arg[1]: Read information for private model selection 
		 * <percentage budget for model selection>;-;- / 0;<speed array of given model>;<height of given model>
		 */			
		String[] selectionArgArr = args[1].trim().split(":");
		if(selectionArgArr.length==1){
			double percentageModelSelection = Double.parseDouble(selectionArgArr[0].trim());
			if(percentageModelSelection>0){
				System.out.println("<--- private model selection with " +percentageModelSelection + " of total budget "+totalBudget+" --->");
				selectionBudget = percentageModelSelection *totalBudget;
				remainBudget = totalBudget - selectionBudget; 
				privateModelSelection(selectionBudget,remainBudget);				
			}else{
				System.err.println("Err: enter a positive privacy budget");
				return;
			}	
		}else if (selectionArgArr.length==2) {
			selectionBudget = 0;
			remainBudget = totalBudget - selectionBudget; 
			String speedArrGiven = selectionArgArr[0];
			String heightGiven = selectionArgArr[1];
			System.out.println("<--- no private model selection, processed with given model HRS"+ speedArrGiven + " of height " + heightGiven + " --->");					
			setupHRSK(speedArrGiven, heightGiven);
		}else{
			
		}
		
		System.out.println("<--- HRS transform of trajectories with model HRS" + conf.convertSpeedArr(optHRSSpeedArr) + "--->");
		rsTransform();
		
		System.out.println("<--- prefix trees construction with model HRS"+ conf.convertSpeedArr(optHRSSpeedArr) + " of height "+ optHeight+"--->");
		prefixTreeConstruction();
		
		
		/*
		 *Arg[2]: Read information for sanitization
		 * <sanitizationType>;<pruning parameter> or ;  
		 * <sanitizationType>: "geometric_adaptiveprune" or "geometric_fixedprune"
		 * <pruning parameter>: delta for geometric_adaptiveprune, threshold for geometric_fixedprune
		 */		
		String[] sanitizeArgArr = args[2].trim().split(":");
		if(sanitizeArgArr.length==2){
			String sanitizeType = sanitizeArgArr[0].trim(); 
			double 	sanitizeThreshold = Double.parseDouble(sanitizeArgArr[1].trim());;			
			System.out.println("<--- prefix trees sanitization with model HRS"+ conf.convertSpeedArr(optHRSSpeedArr) + " of height "+ optHeight + " with budget "+remainBudget+"--->");
			sanitizePostprocessing(sanitizeType,sanitizeThreshold);        	
        }
		

		/*
		 * Arg[3]: Read information for sampling
		 * "dir";<window multiplying factor>;<window size> or "nodir;;"
		 * <window multiplying factor>: default 1.20
		 * <window size>: default 6
		 */
		String[] sampleArgArr = args[3].trim().split(":");
		double incRatio= 1.20;
		int windowSize = 6;
		if (sampleArgArr.length == 3){
			//default setting
			String directionSamplingInd = sampleArgArr[0].trim();
			//specify otherwise
			if(directionSamplingInd.equals("dir")){
				incRatio = Double.parseDouble(sampleArgArr[1].trim());
				windowSize = Integer.parseInt(sampleArgArr[2].trim());				
				System.out.println("<--- sampling from noisy prefix trees with direction sampling with window size " +windowSize + " incremental ratio "+incRatio+"--->");
			}
        }else if (sampleArgArr.length ==1){
			String directionSamplingInd = sampleArgArr[0].trim();
        	if(directionSamplingInd.equals("nodir")){
				incRatio= 1;
				windowSize = 0;
				System.out.println("<--- sampling from noisy prefix trees with no direction sampling--->");
			}
		}
		sample(incRatio, windowSize);

	}
	

	private static void privateModelSelection(double selectionBudget, double remainBudget){		
		PrivateModelSelection ms = new PrivateModelSelection();
		ms.privateModelSelection(conf, new FileIO(), selectionBudget, remainBudget);
		optHRSSpeedArr = ms.getOptHRS();
		optHeight = ms.getOptHeight();
		optHRS = new GridRSS(conf.getMinX(),conf.getMaxX(),conf.getMinY(),conf.getMaxY(),optHRSSpeedArr);
		System.err.println("Optimal model selected is HRS" + conf.convertSpeedArr(optHRSSpeedArr)+" of height "+optHeight);
		
	}

	private static void rsTransform(){			
		String[] inputFilenames = conf.getStandRawDBFile(); //input raw database
		String[] outputFilenames = conf.getOptRSDBFile(optHRSSpeedArr); //output rs-based database

		//double averageRawLength=0;
		//double averageRSLength=0;

		RSTransform rsTransform = new RSTransform();

		for(int i=0;i<conf.getRawNumOfFiles();i++){
			TraceDatabase rawDB = io.readRawDB(inputFilenames[i]);
			//averageRawLength += rawDB.getAverageLength();
			TraceDatabase rsDB = rsTransform.rsTransform_db(rawDB,optHRS);
			//averageRSLength += rsDB.getAverageLength();

			io.writeRSDB(outputFilenames[i], rsDB);		
		}
		//averageRawLength /= conf.getRawNumOfFiles();
		//averageRSLength /= conf.getRawNumOfFiles();
		//System.err.println("averageRawLength:\t" + averageRawLength);
		//System.err.println("averageRSLength:\t" + averageRSLength);		

	}
	


	private static void prefixTreeConstruction(){
		String[] inputFilenames = conf.getOptRSDBFile(optHRSSpeedArr);
		
		PrefixTreeConstruction prefixTreeConst = new PrefixTreeConstruction();

		TraceDatabase rsDB = io.readRSDB(inputFilenames[0], optHRS);
		
		int[] optKArr = new int[optHRS.getSize()];
		for(int i=0; i<optKArr.length; i++){
			optKArr[i] = optHeight;
		}
		
		Forest forest = prefixTreeConst.buildForest(rsDB, optHRS, optKArr);
		System.err.println(inputFilenames[0]);
		
		
		int i=1;
		while(forest.validForestPrefixConsistency() && i<inputFilenames.length){
			System.err.println(inputFilenames[i]);
			rsDB = io.readRSDB(inputFilenames[i], optHRS);
			forest = prefixTreeConst.addForest(forest, rsDB,optHRS,optKArr);
			i++;
		}

		io.writeForest(conf.getTrueForestDBFile(optHRSSpeedArr, optHeight), forest);

	}
	
	private static void sanitizePostprocessing(String sanitizeType, double sanitizeArg){	
		DPSanitizePost sanitize = new DPSanitizePost();

       if(sanitizeType.equals("geometric_adaptiveprune")){
			sanitize = new DPSanitizePost_adaptprune();
			sanitize.setDelta(sanitizeArg);
			System.err.println(sanitizeType+":"+sanitizeArg);

		}else if(sanitizeType.equals("geometric_fixedprune")){
			sanitize = new DPSanitizePost_fixprune(sanitizeArg); 
			System.err.println(sanitizeType+":"+sanitizeArg);

		}else{//take default geometric_adatpive prune
			sanitize = new DPSanitizePost_adaptprune();
			sanitize.setDelta(sanitizeArg);
			System.err.println("geometric_adaptiveprune"+":"+sanitizeArg);
		}

       int[] heightArr = new int[optHRSSpeedArr.length];
       for(int i=0; i<optHRSSpeedArr.length; i++){
    	   heightArr[i] = optHeight;
       }
       Forest forest = io.readForest(conf.getTrueForestDBFile(optHRSSpeedArr, optHeight), optHRS, heightArr);
       Forest noisyForest = sanitize.addNoise(forest, remainBudget, 1); //1 sensitivity at leaf
       Forest postForest = sanitize.postParent(noisyForest);
       Forest nonnegForest = sanitize.nonnegative(postForest);
       io.writeForest(conf.getPostForestDBFile(optHRSSpeedArr, optHeight, totalBudget),nonnegForest);
	}

	private static void sample(double incRatio, int windowSize){
		TraceSample sample = new TraceSample();
		boolean useDir = true;
		if(windowSize==0){
			useDir=false;
			incRatio  = 1;
			windowSize = 1;
		}
		sample.setIncrRatio(incRatio, useDir);
		sample.setWindowSize(windowSize);
		
	    int[] heightArr = new int[optHRSSpeedArr.length];
	    for(int i=0; i<optHRSSpeedArr.length; i++){
	    	heightArr[i] = optHeight;
	    }
	    
	    String[] forestFilenames = conf.getPostForestDBFile(optHRSSpeedArr, optHeight, totalBudget);
	    System.err.println("Read trees from the following files");
	    for(int i=0; i<forestFilenames.length; i++){
	    	System.err.println(forestFilenames[i]);
	    }
		Forest forest = io.readForest(forestFilenames, optHRS, heightArr);

		String[] outputFilenames = conf.getSynetheticDBFile_noisy(optHRSSpeedArr, optHeight, totalBudget, incRatio, windowSize);
		for(int i=0; i<outputFilenames.length; i++){
			TraceDatabase db = sample.sample(forest, conf.getSynPersonNum(), conf.getSynMaxTime());
			io.writeRSDB(outputFilenames[i], db);			
		}
	}

	
	
	private static void setupHRSK(String speedArr, String height){
		String[] optSpeedArrStr = speedArr.split(",");
		optHRSSpeedArr = new double[optSpeedArrStr.length];
		for(int i=0; i<optSpeedArrStr.length; i++){
			optHRSSpeedArr[i] = Double.parseDouble(optSpeedArrStr[i]);
		}
		optHeight = Integer.parseInt(height);
		optHRS = new GridRSS(conf.getMinX(),conf.getMaxX(),conf.getMinY(),conf.getMaxY(),optHRSSpeedArr); 
		//set optHRSSpeedArr, optHeight, and optHRS
	}
	
	
}
