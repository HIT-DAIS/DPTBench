import java.io.File;
import java.util.List;
import java.util.Map;

import org.apache.commons.cli.*;

public class Experiments {
	
	public static void main(String[] args) throws Exception {
	  // Parser
    Options options = new Options();
    Option originalFileOption = new Option("o", "original", true, "original gps trajectory file path");
    originalFileOption.setRequired(true);
    options.addOption(originalFileOption);
    Option syntheticFileOption = new Option("s", "synthetic", true, "synthetic gps trajectory file path");
    syntheticFileOption.setRequired(true);
    options.addOption(syntheticFileOption);

    CommandLineParser parser = new DefaultParser();
    HelpFormatter formatter = new HelpFormatter();
    CommandLine cmd;

    String originalFile = null;
    String syntheticFile = null;

    try {
      cmd = parser.parse(options, args);
      originalFile = cmd.getOptionValue("original");
      syntheticFile = cmd.getOptionValue("synthetic");
    } catch (ParseException e) {
      System.out.println(e.getMessage());
      formatter.printHelp("utility-name", options);
      System.exit(1);
    }
    // End of Parser

		// Part 0: Parameters for utility experimentation
		int numberOfQueries = 200;  // query error
		double queryErrorSanityBound = 0.01; // query error
		int gridSizeForTripErr = 6; // trip error
		int bucketCountForDiameterErr = 20; // diameter & length error
		int gridSizeForFPErr = 6; // frequent pattern mining error
		int minFPsize = 2; // frequent pattern mining error - min pattern length
		int maxFPsize = 8; // frequent pattern mining error - max pattern length
		int topK = 100; // frequent pattern mining error 
		int locCoverageGridSize = 15; // location coverage kendall tau
                double oriSamplingIntval = 3; // original sampling interval
		double syntSamplingIntval = 3; // synthetic sampling interval(?)
		// end of Part 0
		
		// Part 1: Read original data, prepare it for experimentation
		GpsTrajDatabase originalDatabase = new GpsTrajDatabase(originalFile);
		Query[] generatedQueries = Evaluation.generateQueries(
            originalDatabase.getTrajs(), numberOfQueries, originalFile);
		List<Double> boundaries = Util.getDataBoundaries(originalDatabase.getTrajs());
		double minX = boundaries.get(0);
		double maxX = boundaries.get(1);
		double minY = boundaries.get(2);
		double maxY = boundaries.get(3);
		Grid ug = new Grid(gridSizeForFPErr, minX, maxX, minY, maxY);
		List<GridTrajectory> origDBgrid = Util.convertTrajToGridTraj(
            originalDatabase.getTrajs(), ug, true);
		Map<Pattern, Integer> origPatterns = Evaluation.minePatterns(
            origDBgrid, minFPsize, maxFPsize);
		System.out.println("Generated queries and mined patterns for original database.");
		
		// Part 2: Read synthetic datasets and assess their quality
		System.out.format("*********** Read File: %s *********\n", syntheticFile);
		GpsTrajDatabase syntheticDatabase = new GpsTrajDatabase(syntheticFile);
		System.out.println("[-] Query AvRE:\t\t" +
            Evaluation.calculateQueryError(
                originalDatabase.getTrajs(),
                syntheticDatabase.getTrajs(),
                generatedQueries, queryErrorSanityBound));
		System.out.println("[+] Location coverage kendall-tau:\t\t" +
					  Evaluation.locationCoverageKendallTau(
                originalDatabase.getTrajs(), 
					      syntheticDatabase.getTrajs(),
                locCoverageGridSize));
		System.out.println("[+] Frequent pattern F1:\t\t" +
					  Evaluation.patternMiningF1Error(
                origPatterns, topK, syntheticDatabase.getTrajs(),
                ug, minFPsize, maxFPsize));
		System.out.println("[-] Frequent pattern support:\t\t" +
					  Evaluation.patternMiningSupport(
                origPatterns, topK, syntheticDatabase.getTrajs(),
                ug, minFPsize, maxFPsize));
		System.out.println("[-] Trip error:\t\t" + 
		  			Evaluation.calculateTripError(
                originalDatabase.getTrajs(),
                syntheticDatabase.getTrajs(), 
			  		    gridSizeForTripErr));
		System.out.println("[-] Diameter error:\t\t" + 
					  Evaluation.calculateDiameterError(
                originalDatabase.getTrajs(), 
                syntheticDatabase.getTrajs(), 
					      bucketCountForDiameterErr));
		System.out.println("[-] Length error:\t\t" +
					  Evaluation.calculateTravelDistanceError(
                originalDatabase.getTrajs(), 
                syntheticDatabase.getTrajs(), 
					  bucketCountForDiameterErr));
    System.out.println("[-] Time error:\t\t" +
            Evaluation.calculateTravelTimeError(
                originalDatabase.getTrajs(),
                oriSamplingIntval,
                syntheticDatabase.getTrajs(),
                syntSamplingIntval,
                bucketCountForDiameterErr));
	}
}
