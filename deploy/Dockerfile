# 使用最新的 busybox 镜像作为基础
FROM busybox:latest

# 添加作者标签（可选，但良好实践）
LABEL authors="user9"

# 设置工作目录
WORKDIR /app

# 复制脚本到工作目录
COPY stress.sh ./

# 赋予脚本可执行权限
RUN chmod +x stress.sh

# 设置容器的入口点，直接执行脚本
ENTRYPOINT ["sh", "stress.sh"]