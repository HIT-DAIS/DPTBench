import java.util.List;
import java.util.ArrayList;
import java.io.PrintWriter;
import java.util.HashMap;
import java.util.Map;
import java.util.Arrays;

public class Util {
  public static void writeToFile(List<GpsTrajectory> data, String filename) throws Exception {
		PrintWriter writer = new PrintWriter(filename);
		for (int i = 0; i < data.size(); i++) {
			writer.println("#" + i + ":");
			writer.print(">0:");
			GpsTrajectory t = data.get(i);
			for (int j = 0; j < t.getSize(); j++) {
				Point thisp = t.getPoint(j);
				writer.print(thisp.getX() + "," + thisp.getY() + ";");
			}
			writer.print("\r\n"); // windows
		}
		writer.close();
	}

	public static List<Double> getDataBoundaries (List<GpsTrajectory> data) {
		double dataMinX = Double.POSITIVE_INFINITY;
		double dataMinY = Double.POSITIVE_INFINITY;
		double dataMaxX = Double.NEGATIVE_INFINITY;
		double dataMaxY = Double.NEGATIVE_INFINITY;
		for (GpsTrajectory t : data) {
			if (t.getMinXCoord() < dataMinX)
				dataMinX = t.getMinXCoord();
			if (t.getMaxXCoord() > dataMaxX)
				dataMaxX = t.getMaxXCoord();
			if (t.getMinYCoord() < dataMinY)
				dataMinY = t.getMinYCoord();
			if (t.getMaxYCoord() > dataMaxY)
				dataMaxY = t.getMaxYCoord();
		}
		List<Double> tbR = new ArrayList<Double>();
		tbR.add(dataMinX);
		tbR.add(dataMaxX);
		tbR.add(dataMinY);
		tbR.add(dataMaxY);
		return tbR;
	}

  public static long calcKey(int src, int dest, long base) {
    return base * src + dest;
  }

  public static long calcKey(int s, int a, int t, long base) {
    long temp = s;
    temp = temp * base + a;
    temp = temp * base + t;
    return temp;
  }
  
  public static double[][] matrixMultiply(double[][] a, double[][] b) {
     int m1 = a.length;
     int n1 = a[0].length;
     int m2 = b.length;
     int n2 = b[0].length;
     if (n1 != m2) throw new RuntimeException("Illegal matrix dimensions.");
     double[][] c = new double[m1][n2];
     for (int i = 0; i < m1; i++) {
       for (int k = 0; k < n1; k++) {
         for (int j = 0; j < n2; j++) {
           c[i][j] += a[i][k] * b[k][j];
         }
       }
     }
     return c;
  }

  public static List<GpsTrajectory> convertSubCellTrajToTraj(
          List<SubCellTrajectory> input, Grid grid) {
		List<GpsTrajectory> tbr = new ArrayList<GpsTrajectory>();
		for (SubCellTrajectory t : input) {
			GpsTrajectory out = new GpsTrajectory();

			for (SubCell c : t.getCells()) {
				out.addPoint(c.sampleRandomPoint());
			}		
			tbr.add(out);		
		}
		return tbr;
	}

  public static List<GridTrajectory> convertSubCellTrajToGridTraj(
          List<SubCellTrajectory> input, Grid grid) {
		List<GridTrajectory> tbr = new ArrayList<GridTrajectory>();
		for (SubCellTrajectory t : input) {
			GpsTrajectory temp = new GpsTrajectory();

			for (SubCell c : t.getCells()) {
				temp.addPoint(c.sampleRandomPoint());
			}		
      GridTrajectory out = new GridTrajectory(temp, grid, true);
			tbr.add(out);		
		}
		return tbr;
	}


  // for Experiments
  public static List<GridTrajectory> convertTrajToGridTraj(
          List<GpsTrajectory> origDB,
          Grid ug, boolean interp) {
		List<GridTrajectory> tbr = new ArrayList<GridTrajectory>();
		for (GpsTrajectory t : origDB) {
			tbr.add(new GridTrajectory(t, ug, interp));
		}
		return tbr;
	}

  public static int hash(List<Integer> seq, int base) {
    int ret = 0;
    for (int i : seq) {
      ret = ret * base + i;
    }
    return ret;
  }

  public static long doubleHash(List<Integer> seq, int base1, int base2) {
    long ret = (((long)hash(seq, base1)) << 32) | ((long)hash(seq, base2));
    return ret;
  }

	public static Cell getNthDensestCell(
          List<GridTrajectory> origDBgrid,
          Grid grid, int N) {
		List<Cell> cellList = grid.getCells();
		HashMap<Cell, Integer> cellDensities = new HashMap<Cell, Integer>();
		for (Cell c : cellList) 
			cellDensities.put(c, 0);
		for (GridTrajectory t : origDBgrid) {
			for (Cell c : t.getCells()) {
				cellDensities.put(c, cellDensities.get(c)+1);
			}
		}
		Map<Cell, Integer> sortedDensities = Evaluation.sortByValue(cellDensities);
		int currIndex = 1;
		
		for (Map.Entry<Cell, Integer> entry : sortedDensities.entrySet()) {
			if (currIndex != N) {
				currIndex++;
			}
			else {
				return entry.getKey();
			}
		}
		
		// cannot be found? must be error
		return null;		
	}
	
	public static List<GpsTrajectory> getOutlierTrajs (
          List<GpsTrajectory> trajs,
          double[] scores, 
			    int number) {
		List<GpsTrajectory> tbr = new ArrayList<GpsTrajectory>();
		
		double[] copy = Arrays.copyOf(scores, scores.length);
    // System.out.format("scores len: %d, copy len: %d\n", scores.length, copy.length);
		Arrays.sort(copy); // in ascending order
		List<Double> scoresList = new ArrayList<Double>();
		for (int i = 0; i < scores.length; i++) {
			scoresList.add(scores[i]);
		}
		for (int i = 0; i < number; i++) {
			int index = copy.length-1-i; // since copy is in ascending order, begin from last
			double searchForVal = copy[index];
			int foundInTrajs = scoresList.indexOf(searchForVal);
			tbr.add(trajs.get(foundInTrajs));
		}
		
		return tbr;
	}
	
	// normalizes the whole markov transition matrix instead of row by row
	public static List<Double> getMarkovList(List<GridTrajectory> trajs, Grid g) {
		List<Cell> cells = g.getCells();
		// fill actual counts
		double sumAll = 0.0;
		double[][] actualCounts = new double[cells.size()][cells.size()];
		for (int i = 0; i < cells.size(); i++) {
			for (int j = 0; j < cells.size(); j++) {
				actualCounts[i][j] = 0.0;
			}
		}
		for (GridTrajectory t : trajs) {
			List<Cell> trajCells = t.getCells();
			for (int i = 0; i < trajCells.size()-1; i++) {
				Cell thisCell = trajCells.get(i);
				Cell nextCell = trajCells.get(i+1);
				int thisCellIndex = cells.indexOf(thisCell);
				int nextCellIndex = cells.indexOf(nextCell);
				actualCounts[thisCellIndex][nextCellIndex] = 
						actualCounts[thisCellIndex][nextCellIndex] + 1.0;
				sumAll = sumAll + 1.0;
			}
		}
		// normalize and return
		List<Double> tbr = new ArrayList<Double>();
		for (int i = 0; i < cells.size(); i++) {
			for (int j = 0; j < cells.size(); j++) {
				tbr.add(actualCounts[i][j]/sumAll);
			}
		}
		// return
		return tbr;
	}
		
	public static boolean evaluateBayesianAttack(List<Double> TripPrior, List<Double> MarkovPrior, 
			List<GridTrajectory> relevantSubset, Grid grid, double VARTHETA) {
		// find posterior belief of relevantSubset (D_Z)
		List<Double> TripPosterior = 
			(new TripDistribution(relevantSubset, grid, -1)).getTripProbsAsList();
		List<Double> MarkovPosterior = Util.getMarkovList(relevantSubset, grid);
		
		// compute difference between prior and posterior	
		double[] TripPriorArray = Util.convertListDoubleToArray(TripPrior);
		double[] MarkovPriorArray = Util.convertListDoubleToArray(MarkovPrior);
		double[] TripPosteriorArray = Util.convertListDoubleToArray(TripPosterior);
		double[] MarkovPosteriorArray = Util.convertListDoubleToArray(MarkovPosterior);
		//EarthMoversDistance emd = new EarthMoversDistance();
		//double tripEMD = emd.compute(TripPrior, TripPosterior);
		//double markovEMD = emd.compute(MarkovPrior, MarkovPosterior);
		double tripEMD = Evaluation.calcJSD(TripPrior, TripPosterior);
		double markovEMD = Evaluation.calcJSD(MarkovPrior, MarkovPosterior);
		
		// check if EMD > vartheta
		if (tripEMD > VARTHETA) {
			return false;
		} 
		if (markovEMD > VARTHETA) {
			return false;
		}
		return true;
	}
	
	// from stack overflow
	public static double[] convertListDoubleToArray(List<Double> doubles) {
		 double[] target = new double[doubles.size()];
		 for (int i = 0; i < target.length; i++) {
		    target[i] = doubles.get(i).doubleValue();  // java 1.4 style
		 }
		 return target;
	}
	

}
