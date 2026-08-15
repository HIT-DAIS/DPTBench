# README

本仓库是基于[该项工作](https://github.com/git-disl/AdaTrace)代码进行的

# Dataset
```
# didi: https://outreach.didichuxing.com/app-vue/personal?id=1
ll ./dataset/didi

# shenzhou: sunxy@192.168.0.4:/storage/shenzhou-backups
ll ./dataset/shenzhou
```

# Compile
```
# install maven
wget https://mirrors.bfsu.edu.cn/apache/maven/maven-3/3.6.3/binaries/apache-maven-3.6.3-bin.tar.gz
tar -xvzf apache-maven-3.6.3-bin.tar.gz
export PATH=${PATH}:${PWD}/apache-maven-3.6.3/bin

mvn compile
mvn install
```

## Start

### Generate synthetic trajectories (in two-hour increments)
```
for q in `seq 0 11`
do
    echo "[RUN] ${q}/11..."
    java -cp target/adatrace-examples-0.0.1-jar-with-dependencies.jar Main \
        --gpsTrajFile dataset/didi/data/gps.${q} \
        --opathTrajFile dataset/didi/data/opath.${q} \
        --cpathTrajFile dataset/didi/data/cpath.${q} \
        --roadGeometryFile dataset/didi/data/geometry.txt \
        --threadNum 10 \
        --epsilon1 0.3 \
        --epsilon2 0.3 \
        --epsilon3 0.4 \
        --attack false
done
```

### Combine trajectories data of 24 hours
```   
python combine_data.py
```

### Run experiments
```
java -cp target/adatrace-examples-0.0.1-jar-with-dependencies.jar Experiments \
         --original gps.ori \
         --synthetic gps.synt
```
