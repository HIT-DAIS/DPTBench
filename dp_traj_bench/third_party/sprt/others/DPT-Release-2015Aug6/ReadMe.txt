DPT project:

###############################################
Part I: 
Runnable code: DPT-ReleaseV0.1/DPT-ReleaseV0.1.jar

Step 1: Modify DatasetConfigure.properties if necessary, 
   e.g. dataDir = ../DatasetSample/  : directory contains all the data files in step 2 
        raw_fileNum = 2 : number of files in input/ 

Step 2: Data directories: DatasetSample/
   rawInput/ -- samples generated from (Thomas Brinkhoff: Network-based Generator of Moving Objects)
   input/ --  standard trajectory input (transformed from trips in rawInput/)
   RSDB/ -- HRS-transformed trajectories (intermediate results)
   PrefixTree/ -- prefix trees built from HRS-transformed trajectories
   output/ -- synthetic trajectories

Step 3: 
If standard input trajectories are in DatasetSample/input/, we can run in terminal
$cd DPT-ReleaseV0.1/
$java -jar DPT-ReleaseV0.1.jar <args>
<args> format: 
* 4 string args 
* args[0]: <total privacy budget>
* args[1]: <percentage budget for model selection> OR <speed array of given model>:<height of given model>
* args[2]: <sanitizationType>:<pruning parameter>   
* args[3]: "dir":<window multiplying factor>:<window size> or "nodir"

e.g. 		 
$java -jar DPT-ReleaseV0.1.jar 2.0 0.01 geometric_adaptiveprune:0.1 dir:1.20:15
$java -jar DPT-ReleaseV0.1.jar 2.0 800,1600:3 geometric_fixedprune:0.0 dir:1.20:15
$java -jar DPT-ReleaseV0.1.jar 2.0 800,1600:3 geometric_adaptiveprune:0.1 nodir
		
If standard input trajectories are not in DatasetSample/input/, pre-processing of the raw data is required, as explained in Part II using data generated from "Thomas Brinkhoff: Network-based Generator of Moving Objects"

The source code is at DPT-ReleaseV0.1/src 

###############################################
Part II: Thomas Brinkhoff: Network-based Generator of Moving Objects
Source: http://iapg.jade-hs.de/personen/brinkhoff/generator/

step 1: Data Generator -- download of the complete source code CompleteSource21.zip (http://iapg.jade-hs.de/personen/brinkhoff/generator/CompleteSource21.zip) 

step 2: Oldenburg Map -- download of Oldenburg: nodes (http://iapg.jade-hs.de/personen/brinkhoff/generator/OL-Map/oldenburgGen.node.zip ) and edges (http://iapg.jade-hs.de/personen/brinkhoff/generator/OL-Map/oldenburgGen.edge.zip)

step 3: Property file for generator -- download property file in propOL.txt and in RunTime21.zip (http://iapg.jade-hs.de/personen/brinkhoff/generator/RunTime21.zip) and modify the directory setting correspondingly
         
step 4: Unzip CompleteSource21.zip and run DefaultDataGenerator.java in Eclipse, and a GUI will pop out. Set parameters as below and then press comute button
	obj./begin 50000 0 
	obj./time 0 0
	maximum time: 1000
	classes: 1 0 
	max. speed div: 50 
This gives 50000 objects travelling with middle speed with maximum 1000 time points. 
The output is a single file consisting of 50000 objects' trajectories. 
2 samples are 
DatasetSample/rawInput/oldenburg0.dat
DatasetSample/rawInput/oldenburg1.dat 

A simple pre-processing script to process the output into standard input for DPT is  
$java -jar DPT-ReleaseV0.1.jar standard




