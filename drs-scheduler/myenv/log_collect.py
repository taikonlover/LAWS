import math
import os
import queue
import random
import sys
import threading
import time
import json
import networkx as nx
import torch
from attr import attributes
from typing import Dict, List
from dag import early_time, latest_time
from predict import Runtime
from monitor import node_monitor
import numpy as np
from kfp import Client
from dppy.finite_dpps import FiniteDPP
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from LLM_query_new import get_strategy, get_decision, LLM_ask
from prompt_template import DECISION_FORMAT_PROMPT
from kubeflow_component import create_pipeline
from kubernetes import client, config
import pandas
import multiprocessing

from get_connect_rate import GetConnectRate
from add_rate import get_time_rate

"""
TODO:
修改、核实节点的 IP
修改故障的参数
"""

node1 = ('10.152.93.145', 'k8snode1')  # 云服务器
node2 = ('10.152.52.211', 'k8snode2')
node3 = ('10.152.122.10', 'k8snode3')
node4 = ('10.152.53.183', 'k8snode4')
node5 = ('10.152.27.183', 'k8snode5')
node6 = ('10.152.76.226', 'k8snode6')

nodes = [node1, node2, node3, node4, node5, node6]

fog_node = ['k8snode2', 'k8snode3', 'k8snode4', 'k8snode5', 'k8snode6']

ALGORITHM = 'k8s'
LAMDA = 13
theta = 0.7
os.makedirs(
    f'/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/clusterscale/have6/{ALGORITHM}/cluster',
    exist_ok=True)
os.makedirs(
    f'/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/clusterscale/have6/{ALGORITHM}/tasks',
    exist_ok=True)


class Fault:
    def __init__(self, node, is_fog):
        self.state = True
        self.node = node
        self.alpha = random.uniform(300, 600)
        self.beta = random.uniform(1, 2)
        self.mu = random.uniform(4.5, 4.79)
        # self.alpha = 1
        # self.beta = 1
        # self.mu = 1
        config.load_kube_config()  # 或 config.load_kube_config()
        self.v1 = client.CoreV1Api()
        self.appv1 = client.AppsV1Api()
        if is_fog:
            thread = threading.Thread(target=self.change_state)
            thread.start()

    def change_state(self):
        fail = {
            "metadata": {
                "labels": {
                    'fault': 'True'  # 设置为None表示删除该键
                }
            }
        }
        ok = {
            "metadata": {
                "labels": {
                    'fault': None  # 设置为None表示删除该键
                }
            }
        }
        while True:
            if self.state == True:
                self.v1.patch_node(self.node, ok)
                deployment = self.appv1.read_namespaced_deployment(
                    name=f'fault-{self.node}',
                    namespace='kube-system',
                )

                # 修改副本数
                deployment.spec.replicas = 0

                # 更新Deployment
                try:
                    self.appv1.patch_namespaced_deployment(
                        name=f'fault-{self.node}',
                        namespace='kube-system',
                        body=deployment
                    )
                except:
                    pass

                t = random.weibullvariate(self.alpha, self.beta)
                print(f"{self.node}fail after", t)
                time.sleep(t)
                self.state = False
                self.v1.patch_node(self.node, fail)
                deployment = self.appv1.read_namespaced_deployment(
                    name=f'fault-{self.node}',
                    namespace='kube-system',
                )

                # 修改副本数
                deployment.spec.replicas = 1
                try:
                    # 更新Deployment
                    self.appv1.patch_namespaced_deployment(
                        name=f'fault-{self.node}',
                        namespace='kube-system',
                        body=deployment
                    )
                except:
                    pass
            if self.state == False:
                self.v1.patch_node(self.node, fail)
                deployment = self.appv1.read_namespaced_deployment(
                    name=f'fault-{self.node}',
                    namespace='kube-system',
                )

                # 修改副本数
                deployment.spec.replicas = 1
                try:
                    # 更新Deployment
                    self.appv1.patch_namespaced_deployment(
                        name=f'fault-{self.node}',
                        namespace='kube-system',
                        body=deployment
                    )
                except:
                    pass

                t = random.lognormvariate(mu=self.mu, sigma=1)
                print(f"{self.node}repair after", t)
                time.sleep(t)
                self.state = True
                self.v1.patch_node(self.node, ok)
                deployment = self.appv1.read_namespaced_deployment(
                    name=f'fault-{self.node}',
                    namespace='kube-system',
                )

                # 修改副本数
                deployment.spec.replicas = 0
                try:
                    # 更新Deployment
                    self.appv1.patch_namespaced_deployment(
                        name=f'fault-{self.node}',
                        namespace='kube-system',
                        body=deployment
                    )
                except:
                    pass

    def get_state(self):
        return self.state


class Log:
    """
    单个节点的日志收集
    """

    def __init__(self, node):
        self.monitor = node_monitor(node[0], node[1])
        if node[1] == 'k8snode1':
            self.fault = Fault(node[1], False)
        else:
            self.fault = Fault(node[1], True)
        self.node_name = node[1]

    def get_state(self):
        """
        以字典的形式返回节点状态
        :return:
        """
        a_log = dict()
        a_log['node_name'] = self.node_name
        a_log['fault'] = self.fault.get_state()
        state = self.monitor.getState()
        a_log['cpu_usage_rate'] = state[0]
        a_log['mem_usage_rate'] = state[1]
        a_log['net_in'] = state[2]
        a_log['net_out'] = state[3]
        a_log['disk_read'] = state[4]
        a_log['disk_write'] = state[5]
        return a_log


class Logs:
    """
    整个集群状态信息的管理
    """

    def __init__(self, nodes):
        # self.log_data = queue.Queue(maxsize=10000)
        self.log_data: List = multiprocessing.Manager().list()
        self.logs = []
        self.lock = multiprocessing.Lock()
        for node in nodes:
            self.logs.append(Log(node))
        th = threading.Thread(target=self.write_log)
        th.start()
        while len(self.log_data) < 1:
            time.sleep(20)

        print("[INFO] logs queue is Initialized !")

    def write_log(self):
        while True:
            tmplog = dict()
            tmplog['timestamp'] = time.time()
            node_state = []
            for log in self.logs:
                node_state.append(log.get_state())
            tmplog['nodes_state'] = node_state
            with self.lock:
                if len(self.log_data) == 10000:
                    self.log_data.pop(0)
                self.log_data.append(tmplog)
            with open(
                    f'/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/clusterscale/have6/{ALGORITHM}/cluster/when{tmplog['timestamp']}.json',
                    'w') as f:
                json.dump(tmplog, f)
                f.flush()
            time.sleep(30)  ## 30 s 采样一次
            # time.sleep(1)

    def get_logs(self, from_stamp, to_stamp, reference_time):
        """
        获取数据的开始和结束时间
        :param reference_time: 参考时间, 在这个时间前面的日志时间戳为负，在这个时间后面的为正
        :param from_stamp:
        :param to_stamp:
        :return:
        """
        res = []
        with self.lock:
            for log in self.log_data:
                if from_stamp <= log['timestamp'] <= to_stamp:
                    log_ = dict()
                    log_['relative_time'] = log['timestamp'] - reference_time
                    log_['node_state'] = log['nodes_state']
                    res.append(log_)
        return f'{res}'


class Task:
    """
    任务脚本
    """
    id = 0

    def __init__(self, node_num=10, call_rate=0.5, name=None):
        if name is None:
            self.name = f'task_{self.id}'
            self.id = self.id + 1
        else:
            self.name = name

        node_name = [f'{self.name}_{i}' for i in range(node_num)]
        self.dag = nx.DiGraph()
        self.dag.add_nodes_from(node_name)

        for i in self.dag.nodes():
            for j in self.dag.nodes():
                if i != j and not nx.has_path(self.dag, j, i) and random.uniform(0, 1) < call_rate:
                    self.dag.add_edge(i, j)

        for node in self.dag.nodes():
            cpu = int(random.uniform(1, 98))
            memory = int(random.uniform(1, 7))
            disk = 0
            t = int(random.uniform(1, 46395))
            run = Runtime()
            run_time = run.predict([[cpu, memory, t]])

            self.dag.nodes[node]['cpu'] = cpu
            self.dag.nodes[node]['memory'] = memory
            self.dag.nodes[node]['disk'] = disk
            self.dag.nodes[node]['t'] = t
            self.dag.nodes[node]['run_time'] = float(run_time[0])
            self.dag.nodes[node]['filein'] = float(disk / run_time[0] * 0.6 * (1 << 20))
            self.dag.nodes[node]['fileout'] = float(disk / run_time[0] * 0.4 * (1 << 20))

        node_att = []
        g_node = list(self.dag.nodes())
        for node in self.dag.nodes():
            node_att.append(self.dag.nodes[node]['run_time'])

        ed = [[], []]
        for u, v in self.dag.edges():
            ed[0].append(g_node.index(u))
            ed[1].append(g_node.index(v))
        node_att = torch.tensor(node_att)
        node_att = node_att.unsqueeze(-1)
        ed = torch.tensor(ed)
        et = early_time()
        lt = latest_time()
        ett = et(ed, node_att)
        ft = ett + node_att
        ft = torch.max(ft)
        ltt = lt(ed, node_att)
        self.expect_run_time = ft.item()
        ft = torch.full_like(ett, ft.item())
        freet = ft - ett - ltt
        rate = node_att / freet
        sum_of_rate = torch.sum(rate).item()
        rate = rate.tolist()
        self.cpu_avg = 0
        for node in self.dag.nodes():
            self.cpu_avg += self.dag.nodes[node]['cpu'] * rate[g_node.index(node)][0]
            self.dag.nodes[node]['loss_rate'] = float(rate[g_node.index(node)][0])  ## new
        self.cpu_avg /= sum_of_rate

        self.mem_avg = 0
        for node in self.dag.nodes():
            self.mem_avg += self.dag.nodes[node]['memory'] * rate[g_node.index(node)][0]
        self.mem_avg /= sum_of_rate

        self.disk_avg = 0
        for node in self.dag.nodes():
            self.disk_avg += self.dag.nodes[node]['disk'] * rate[g_node.index(node)][0]
        self.disk_avg /= sum_of_rate

        self.timestamp = time.time()
        self.run_time_score = None
        self.decision_score = None
        self.score = None
        """
        对任务执行的打分
        """
        self.env_log = []
        """
        部署任务前后的环境变化
        """

    def get_task_log(self):
        show_dict = dict()
        show_dict['timestamp'] = self.timestamp
        show_dag = nx.DiGraph(self.dag)
        for node in show_dag.nodes():
            show_dag.nodes[node].pop('disk')
            show_dag.nodes[node].pop('t')
            show_dag.nodes[node].pop('nodeName')
        dag_ = nx.node_link_data(show_dag, edges="edges")
        dag_dict = dict()
        dag_dict['nodes'] = dag_['nodes']
        dag_dict['edges'] = dag_['edges']
        show_dict['task_dag'] = dag_dict
        decision = []
        for node in self.dag.nodes():
            dec = dict()
            dec['id'] = node
            dec['nodeName'] = self.dag.nodes[node]['nodeName']
            decision.append(dec)
        show_dict['decision'] = decision
        show_dict['env_log'] = self.env_log
        show_dict['cpu_avg'] = self.cpu_avg
        show_dict['mem_avg'] = self.mem_avg
        show_dict['disk_avg'] = self.disk_avg
        show_dict['run_time_score'] = self.run_time_score
        show_dict['decision_score'] = self.decision_score
        # show_dict['score'] = self.score
        show_dict['env_log'] = self.env_log
        thetavar = theta
        show_dict['score'] = (1 - thetavar) * self.decision_score + thetavar * self.run_time_score
        return show_dict


class Tasks:
    def __init__(self):
        self.task_queue = queue.Queue(maxsize=100)
        tmp_q = []
        for i in range(105):
            try:
                with open(f'./k8s_sch_log3/task_{i}', 'r') as f:
                    json_data = json.load(f)
                score = float(json_data['run_time_score']) * float(json_data['decision_score'])
                cpu_avg = float(json_data['cpu_avg'])
                mem_avg = float(json_data['mem_avg'])
                disk_avg = float(json_data['disk_avg'])
                json_data.pop('run_time_score')
                json_data.pop('decision_score')
                dag = json_data["task_dag"]
                nodes = dag["nodes"]
                ed = dag["edges"]
                time_rate = get_time_rate(nodes, ed)
                for i in range(len(nodes)):
                    nodes[i]['loss_rate'] = time_rate[i]
                json_data['score'] = score
                json_data['cpu_avg'] = cpu_avg
                json_data['mem_avg'] = mem_avg
                json_data['disk_avg'] = disk_avg
                tmp_q.append(json_data)
                # self.task_queue.put(json_data)
            except:
                continue
        for i in range(105):
            try:
                with open(f'./k8s_sch_log4/task_{i}', 'r') as f:
                    json_data = json.load(f)
                score = theta * float(json_data['run_time_score']) + (1 - theta) * float(json_data['decision_score'])
                cpu_avg = float(json_data['cpu_avg'])
                mem_avg = float(json_data['mem_avg'])
                disk_avg = float(json_data['disk_avg'])
                json_data.pop('run_time_score')
                json_data.pop('decision_score')
                dag = json_data["task_dag"]
                nodes = dag["nodes"]
                ed = dag["edges"]
                time_rate = get_time_rate(nodes, ed)
                for i in range(len(nodes)):
                    nodes[i]['loss_rate'] = time_rate[i]
                json_data['score'] = score
                json_data['cpu_avg'] = cpu_avg
                json_data['mem_avg'] = mem_avg
                json_data['disk_avg'] = disk_avg
                tmp_q.append(json_data)
                # self.task_queue.put(json_data)
            except:
                continue
        tasks = self.sample_task(tmp_q)
        for task in tasks:
            self.put_task(task)

    def put_task(self, task: Dict):
        if task['score'] is None:
            return
        # task['score'] = (1 - theta) * float(task['decision_score']) + theta * float(task['run_time_score'])
        if self.task_queue.full():
            self.task_queue.get()
        self.task_queue.put(task)

    def sample_task(self, task: List = None):
        if task is None:
            tasks = list(self.task_queue.queue)
        else:
            tasks = task
        """
        DPP 采样
        """
        feature = []
        for task_ in tasks:
            f = [float(task_['cpu_avg']), float(task_['mem_avg']), float(task_['disk_avg']), float(task_['score'])]
            feature.append(f)
        feature = np.array(feature)
        # print(feature)
        L = feature.dot(feature.T)
        rank = np.linalg.matrix_rank(L)
        # print(L)
        DPP = FiniteDPP('likelihood', **{'L': L})
        k = min(3, rank)
        DPP.sample_exact_k_dpp(size=k)
        DPP_tasks = []
        # print(DPP.list_of_samples)
        for idx in DPP.list_of_samples[0]:
            DPP_tasks.append(tasks[idx])
        return DPP_tasks
        # """
        # K-Nearest Neighbors 选择
        # """
        # feature = []
        # for task_ in DPP_tasks:
        #     f = [float(task_['cpu_avg']), float(task_['mem_avg']), float(task_['disk_avg'])]
        #     feature.append(f)
        # sample = [[task.cpu_avg, task.mem_avg, task.disk_avg]]
        # X = feature
        # scaler = StandardScaler()
        # X_scaled = scaler.fit_transform(X)
        # sample_scaled = scaler.transform(sample)
        #
        # # 构建模型并查询k=2个最近邻
        # nn = NearestNeighbors(n_neighbors=2, metric='euclidean')
        # nn.fit(X_scaled)
        # _, indices = nn.kneighbors(sample_scaled)
        # res = []
        # for idx in indices[0]:
        #     res.append(DPP_tasks[idx])
        # return res


logs_queue = Logs(nodes)
task_queue = Tasks()
print("[INFO] task_queue initalized over!")
get_rate = GetConnectRate()


def create_task(idx):
    global logs_queue, task_queue, get_rate
    n = random.randint(4, 10)
    los_rate = random.uniform(0.3, 0.7)
    c_r = get_rate.get_rate([[n, los_rate]])
    task = Task(node_num=n, call_rate=c_r[0], name=f'task_{idx}')

    # sample_task = task_queue.sample_task(task)
    # sample_task = None
    now = time.time()
    log = logs_queue.get_logs(now - 90, now, now)
    # log = logs_queue.get_logs(now - 3, now, now)

    return log, task


Flag_of_q = True


def get_decision1(log, task_dict):
    prompt = [
        {
            'role': 'user',
            "content": f'这是最近各个节点是否发生故障和资源使用{str(log)}。这是待调度的任务{task_dict}'
        }, DECISION_FORMAT_PROMPT
    ]
    response = LLM_ask(prompt, json_format=True)
    return response


def run_and_trace_task(after, idx):
    global Flag_of_q
    # if idx == 0:
    #     with open(f'./{ALGORITHM}/with{LAMDA}/description', 'a') as f:
    #         f.write(f'the experiment start at {time.time()}\n')
    #         f.flush()
    # if idx == 100:
    #     with open(f'./{ALGORITHM}/with{LAMDA}/description', 'a') as f:
    #         f.write(f'the last task at {time.time()}\n')
    #         f.flush()
    time.sleep(after)
    log, task = create_task(idx)
    # print(f"-------------------task_{idx} 1")
    task_show = nx.node_link_data(task.dag, edges='edges')
    task_dict = dict()
    task_dict['nodes'] = task_show['nodes']
    task_dict['edges'] = task_show['edges']
    # decisions = get_decision(log, task_dict)
    decisions = get_decision1(log, task_dict)
    decisions = json.loads(decisions)
    decisions = decisions['decisions']
    print("decisions:-----------------------------\n", decisions)
    if idx >= 100:
        Flag_of_q = False
    cnt = 0
    s = 0

    for decision in decisions:
        cnt += 1
        no = decision['id']
        task.dag.nodes[no]['nodeName'] = decision['nodeName']
        if decision['nodeName'] in fog_node:
            s += 1

    fog_rate = s / cnt
    # print(f"-------------------task_{idx} 2")

    pipe = create_pipeline(task.name, task.dag)
    client = Client(host='http://10.154.22.10:30080', namespace='workload')
    res_ = client.create_run_from_pipeline_func(pipe)
    res = res_.wait_for_run_completion()
    # print(f"-------------------task_{idx} 3")

    if res.state != 'SUCCEEDED':
        client.delete_run(res_.run_id)
        return
    run_time = (res.finished_at - res.created_at).total_seconds()
    time_rate = task.expect_run_time / run_time
    task.run_time_score = time_rate
    task.decision_score = fog_rate
    task.env_log = logs_queue.get_logs(task.timestamp - 90, task.timestamp + run_time, task.timestamp)
    task_queue.put_task(task.get_task_log())
    client.delete_run(res_.run_id)
    # print(f"-------------------task_{idx} 4")

    with open(
            f"/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/clusterscale/have6/{ALGORITHM}/tasks/task_{idx}.json",
            'w') as f:
        json.dump(task.get_task_log(), f)
        f.flush()
    print(task.name, "saved")


def update_stratege():
    print("update stratege start...")
    while True:
        if not Flag_of_q:
            break
        try:
            time.sleep(600)
            tasks = task_queue.sample_task()
            tasks = str(tasks)
            get_strategy(tasks)
        except:
            pass


if __name__ == '__main__':
    # logs = logs(nodes)
    # while True:
    #     print(logs.get_logs())
    #     time.sleep(1)
    # for _ in range(10):
    #     task = Task()
    #     for no in task.dag.nodes():
    #         task.dag.nodes[no]['is_fog'] = False if random.random() < 0.5 else True
    #     task.env_log = logs_queue.get_logs(task.timestamp - 600, task.timestamp + 600, task.timestamp)
    #     task.score = random.uniform(0, 2)
    #     task_queue.put_task(task.get_task_log())
    #
    # task = Task()
    # print(task_queue.sample_task(task))
    from multiprocessing import Pool, Process
    import numpy as np

    # tasks = task_queue.sample_task()
    # get_strategy(tasks)
    # p = Process(target=update_stratege)
    # p.start()
    idx = 0
    while idx < 105:
        t = np.random.poisson(lam=LAMDA)
        times = np.random.uniform(0, 600, t)
        times.sort()
        pool = Pool(t + 5)
        for t in times:
            print('------------', t)
            if idx < 105:
                pool.apply_async(run_and_trace_task, (t, idx))
                idx += 1
        time.sleep(600)
    """
    ['__class__', '__delattr__', '__dict__', '__dir__', '__doc__', '__eq__', '__format__', '__ge__', '__getattribute__', '__getstate__', '__gt__', '__hash__', '__init__', '__init_subclass__', '__le__', '__lt__', '__module__', '__ne__', '__new__', '__reduce__', '__reduce_ex__', '__repr__', '__setattr__', '__sizeof__', '__str__', '__subclasshook__', '__weakref__', 'cpu_avg', 'dag', 'disk_avg', 'env_log', 'expect_run_time', 'get_task_log', 'id', 'mem_avg', 'name', 'score', 'timestamp']
    cpu_avg: 14.783085585179798
    dag: DiGraph with 10 nodes and 24 edges
    disk_avg: 1.3053788117726663
    env_log: []
    expect_run_time: 325.2013545533416
    get_task_log: <bound method Task.get_task_log of <__main__.Task object at 0x79f621922ed0>>
    id: 1
    mem_avg: 2.0894951717390056
    name: task_0
    score: None
    timestamp: 1742373896.3038948
    """
    # for i in range(20):
    #     task = Task(node_num=3)
    #     task.score = random.random()
    #     for n in task.dag.nodes():
    #         task.dag.nodes[n]['is_fog'] = True if random.random() < 0.5 else False
    #     task.env_log = logs_queue.get_logs(task.timestamp - 600, task.timestamp)
    #     task_queue.put_task(task)
    #
    # run_and_trace_task()