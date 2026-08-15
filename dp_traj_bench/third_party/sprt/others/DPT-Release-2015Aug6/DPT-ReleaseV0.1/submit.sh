#!/bin/bash
JOB_NAME=java #TODO: 你的任务
JOB_FILE=submit.job
sbatch -J ${JOB_NAME} \
       -p cpu \
       -t 96:0:0 \
       -N 1 \
       --cpus-per-task=36 \
       -o logs/${JOB_NAME}_didi_0.5.log \
       -e logs/${JOB_NAME}_didi_0.5.err \
       ${JOB_FILE}
