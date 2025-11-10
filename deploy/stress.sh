#!/bin/bash

# 设置你想要ping的目标地址
TARGET="10.154.22.10"

echo "开始执行ping命令，目标: $TARGET. 按 CTRL+C 停止."

# 无限循环
while true
do
  # 执行ping命令
  # -c 4 表示每次发送4个数据包。如果不加这个参数，ping会一直发送。
  echo "-----------------------------------"
  echo "在 $(date) 执行ping..."
  ping -c 20 $TARGET

  # 等待10秒
  echo "等待10秒后再次执行..."
  sleep 3
done