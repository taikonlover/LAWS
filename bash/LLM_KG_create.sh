#!/bin/bash
# 创建负载
kubectl apply -f /mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/deploy/apps/stress.yaml
#创建调度请求
kubectl apply -f /mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/schedule_policy.yaml
# 创建文件夹
# 修改配置（文件路径，参数）

#kubectl apply -f /mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/bash/scale_limit.yaml