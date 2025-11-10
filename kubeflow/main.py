from kfp import dsl
import random

@dsl.pipeline(name='random-dag-pipeline')
def random_dag_pipeline():
    tasks = []
    # 随机生成 3-5 个任务节点
    num_tasks = random.randint(3,  5)
    for i in range(num_tasks):
        task = create_microservice_task(name=f'service-{i}')
        tasks.append(task)

        # 随机设置依赖关系（示例：每个任务随机依赖前序任务）
    for i in range(1, num_tasks):
        prev_task = random.choice(tasks[:i])
        tasks[i].after(prev_task)

from kfp.components  import create_component_from_func

def microservice_task(
        input_param: str,
        output_path: dsl.OutputPath(str)
):
    import requests
    # 调用微服务接口（示例）
    response = requests.post(
        "http://microservice-url/process",
        json={"data": input_param}
    )
    with open(output_path, 'w') as f:
        f.write(response.text)

microservice_op = create_component_from_func(
    func=microservice_task,
    base_image='python:3.8',
    packages_to_install=['requests']
)

@dsl.pipeline
def data_pipeline():
    task1 = microservice_op(input_param="initial_data")
    task2 = microservice_op(input_param=task1.output)

from kfp import compiler
import kfp
compiler.Compiler().compile(
    pipeline_func=random_dag_pipeline,
    package_path='random_dag_pipeline.yaml'
)

# 通过 Kubeflow Client 提交
client = kfp.Client(host='<pipeline-ui-url>')
client.create_run_from_pipeline_package(
    'random_dag_pipeline.yaml',
    arguments={}
)