#!/bin/bash
## cpu memory disk t
sysbench --events=$4 --threads=$1 --time=600 cpu --cpu-max-prime=$4 run &
sysbench --events=$4 --threads=$1 --time=600 memory --memory-total-size=$2G run &
#sysbench --events=$4 --threads=$1 --time=600 fileio --file-total-size=$3M --file-test-mode=rndrw prepare && \
#sysbench --events=$4 --threads=$1 --time=600 fileio --file-total-size=$3M --file-test-mode=rndrw run && \
#sysbench --events=$4 --threads=$1 --time=600 fileio --file-total-size=$3M --file-test-mode=rndrw cleanup &
wait