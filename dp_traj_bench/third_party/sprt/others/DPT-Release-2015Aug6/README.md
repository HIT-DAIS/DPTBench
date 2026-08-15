# How to Run DPT Code

1. run command
```
mv DatasetSample DatasetSample.bak
mkdir -p DatasetSample/input
mkdir -p DatasetSample/output
mkdir -p DatasetSample/PrefixTree
mkdir -p DatasetSample/rawInput
mkdir -p DatasetSample/RSDB
```
2. put original data into `DatasetSample/input`
3. update `DPT-ReleaseV0.1/DatasetConfigure.properties`
4. generate synt trajs
```shell
cd DPT-ReleaseV0.1
java -jar DPT-ReleaseV0.1.jar <args>

# <args> format: 
# * 4 string args 
# * args[0]: <total privacy budget>
# * args[1]: <percentage budget for model selection> OR <speed array of given model>:<height of given model>
# * args[2]: <sanitizationType>:<pruning parameter>   
# * args[3]: "dir":<window multiplying factor>:<window size> or "nodir"

# e.g. 		 
# $java -jar DPT-ReleaseV0.1.jar 2.0 0.01 geometric_adaptiveprune:0.1 dir:1.20:15
# $java -jar DPT-ReleaseV0.1.jar 2.0 800,1600:3 geometric_fixedprune:0.0 dir:1.20:15
# $java -jar DPT-ReleaseV0.1.jar 2.0 800,1600:3 geometric_adaptiveprune:0.1 nodir
# nohup java -jar DPT-ReleaseV0.1.jar 2.0 0.01 geometric_adaptiveprune:0.1 dir:1.20:15 &>log2.txt &
```
