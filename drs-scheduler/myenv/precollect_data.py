import threading
import time
import json
import random
from kfp import Client
from log_collect import Task
from log_collect import logs_queue
from kubeflow_component import create_pipeline
from get_connect_rate import GetConnectRate
from kubernetes import client, config
from log_collect import ALGORITHM, LAMDA
def get_node(componet_name:str):
    config.load_kube_config()  # 或 config.load_kube_config()
    componet_name = componet_name.replace("_", "-")
    namespace = "kubeflow"
    v1 = client.CoreV1Api()

    # 获取Pod对象
    pod_list = v1.list_namespaced_pod(namespace=namespace)

    for pod in pod_list.items:
        if f'{componet_name}-system-container-impl' in pod.metadata.name:
            return pod.spec.node_name

fog_node = ['k8snode2', 'k8snode3', 'k8snode4', 'k8snode5', 'k8snode6']

get_rate = GetConnectRate()

def collect_data(after, idx):
    """
    创建日志记录
    :return: 日志对象
    """
    """
    TODO:
    对每一个任务需要添加决策(is_fog)
    决策评分(score), 日志采集(env_log)
    """
    global get_rate
    print(after, f"task{idx}------------------------")
    time.sleep(after)
    n = random.randint(4, 10)
    los_rate = random.uniform(0.3, 0.7)
    c_r = get_rate.get_rate([[n, los_rate]])
    task = Task(node_num=n, call_rate=c_r[0], name=f'task_{idx}')
    # for no in task.dag.nodes:
    #     task.dag.nodes[no]['is_fog'] = True if random.random() < 0.5 else False
    print(idx, 1, '------------------------------------------')
    pipe = create_pipeline(task.name, task.dag)
    client = Client(host='http://10.154.22.10:30080', namespace='workload')

    task.timestamp = time.time()
    res_ = client.create_run_from_pipeline_func(pipe)
    res = res_.wait_for_run_completion()
    """
    TODO: 获取决策数据，并计算决策得分
    """
    print(res.state)
    if res.state != 'SUCCEEDED':
        return

    print(f"begin to log the task{idx}")
    run_time = (res.finished_at - res.scheduled_at).total_seconds()
    cnt_fog = 0
    for no in task.dag.nodes:
        nodeName = get_node(no)
        is_fog = nodeName in fog_node
        task.dag.nodes[no]['nodeName'] = nodeName
        if is_fog:
            cnt_fog += 1
    print(f"task{idx} expect_time: {task.expect_run_time}, running time: {run_time}")
    task.run_time_score = task.expect_run_time / run_time
    task.decision_score = cnt_fog / len(task.dag.nodes)
    task.env_log = logs_queue.get_logs(task.timestamp - 600, task.timestamp + run_time, task.timestamp)
    with open(
            f"/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/clusterscale/have6/{ALGORITHM}/tasks/task_{idx}.json",
            'w') as f:
        json.dump(task.get_task_log(), f)
        f.flush()
    print(f"have saved task_{idx}")
    client.delete_run(res_.run_id)

if __name__ == '__main__':
    # for i in range(100):
    #     t = random.uniform(5, 10)
    #     time.sleep(t)
    #     th = threading.Thread(target=collect_data, args=(0,i))
    #     th.start()
    # collect_data(0, 1)

    from multiprocessing import Pool
    import numpy as np
    idx = 0
    while idx < 105:
        t = np.random.poisson(lam=LAMDA)
        # t = max(int(np.random.exponential(scale=LAMDA)), 1)
        # t = int(np.random.normal(loc=13, scale=2/3))
        times = np.random.uniform(0, 600, t)
        times.sort()
        pool = Pool(t)
        for t in times:
            if idx < 105:
                pool.apply_async(collect_data, (t, idx))
                idx += 1
        time.sleep(600)