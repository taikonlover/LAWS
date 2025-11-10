.
├── Dockerfile // 创建任务的镜像 Dockerfile 文件
├── dqn.py // 做出决策的强化学习模型
├── myenv
│   ├── dag.py // 计算任务的预计完成时间、最早完成时间、松弛时间
│   ├── __init__.py
│   ├── K8sEnv.py // 强化学习交互的环境
│   ├── kubectl.py // 测试 kubectl 获取监控
│   ├── kubeflow_component.py // 创建 kubeflow 任务流
│   ├── LLM_query.py // 像 LLM 发送请求，prompt 设计
│   ├── log_collect.py // 创建任务、监控、收集数据
│   ├── monitor.py // 监控集群
│   ├── predict.py // 根据任务参数预测组件运行时间
│   ├── test.py 
│   └── try.py
├── README.md
└── requirements.txt



在.\drs-scheduler\myenv\LLM_query.py 中配置LLMtoken，具体参数请查看LLM请求参数
