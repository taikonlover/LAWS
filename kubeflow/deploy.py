from kfp import dsl

# 定义一个简单的组件（任务）
@dsl.component(
    packages_to_install=['pandas']
)
def my_task(param1: str, param2: str) -> None:
    param1 = int(param1)
    import pandas as pd
    print(f"Running task with parameters: {param1}, {param2}")
    # 模拟任务逻辑
    if param1 < 0:
        raise ValueError("param1 must be non-negative")
    df = pd.DataFrame({'A': [param1], 'B': [param2]})
    print(df)

# 定义Pipeline
@dsl.pipeline(
    name='My Pipeline',
    description='A simple pipeline with retry mechanism'
)
def my_pipeline(param1:str, param2:str):
    # 调用任务并设置重试次数为3次
    my_task(param1=param1, param2=param2).set_retry(3)


from kfp import compiler

compiler.Compiler().compile(my_pipeline, 'pipeline.yaml')

from kfp.client import Client

client = Client(host='http://10.154.22.10:30080', namespace='workload')
client.create_run_from_pipeline_func(my_pipeline, arguments={
        'param1': '1',
        'param2': '2'
    })
# run = client.create_run_from_pipeline_package(
#     'pipeline.yaml',
#     arguments={
#         'param1': '1',
#         'param2': '2'
#     },
# )