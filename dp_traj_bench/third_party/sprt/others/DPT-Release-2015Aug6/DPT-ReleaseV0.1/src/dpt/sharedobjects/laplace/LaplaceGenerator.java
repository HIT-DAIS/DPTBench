package dpt.sharedobjects.laplace;

import java.util.Random;

public class LaplaceGenerator {

	Random doubleGenerator;
	//double lambda;
		
	public LaplaceGenerator(){
		doubleGenerator = new Random();
	}
		
	public double generateNoise(double lambda){
		double noise = 0;
		double u = doubleGenerator.nextDouble();
		u= u-0.5;
		
		if(u>0){
			noise = lambda*(-1)*Math.log(1-2*u);
		}else{
			noise = lambda*Math.log(1+2*u);
		}			
		
		return noise;
	}
		

}

