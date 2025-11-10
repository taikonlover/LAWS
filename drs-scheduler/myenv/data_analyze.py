import json
import math
import os
import numpy as np


def task_score(dir:str, cnt:int):
    dec_score = 0.
    run_score = 0.
    score = 0.
    cnt = 0
    for i in range(30):
        try:
            with open(f'{dir}/task_{i}.json', 'r') as f:
                json_data = json.load(f)
            dec_score += float(json_data['decision_score'])
            run_score += float(json_data['run_time_score'])
            score += float(json_data['score'])
            cnt += 1
        except:
            pass
    dec_score /= cnt
    run_score /= cnt
    print(cnt)
    print(dec_score, run_score, dec_score * run_score, score / cnt, 0.3 * dec_score + 0.7 * run_score)

fog_node = ['k8snode2', 'k8snode3', 'k8snode4', 'k8snode5', 'k8snode6']

def energy(a, b):
    # if a/b < 0.8:
    #     return a/b * 50 * 30
    # else:
    #     return 0.8 * 50 * 30 + (a/b - 0.8) * 200 * 30
    return a/b * 50 * 30

cnt = 0

def env_score(dir:str, ft, et):
    file_list = os.listdir(dir)
    cpu_work = 0.
    mem_work = 0.
    t = 0
    minn_cpu = [100]*6
    minn_mem = [100]*6
    for file in file_list:
        if not os.path.isfile(os.path.join(dir, file)):
            continue
        json_data = json.load(open(os.path.join(dir, file), 'r'))
        # if ft <= float(json_data['timestamp']) <= et:
        nodes = json_data['nodes_state']
        for node in nodes:
            # if node['node_name'] == 'k8snode1':
            #     cloud += (float(node["cpu_usage_rate"]) + float(node["mem_usage_rate"])) / 2
            # else:
            #     tmpfogcpu += node["cpu_usage_rate"]
            #     tmpfogmem += node["mem_usage_rate"]
            #     pass
            if float(node['cpu_usage_rate']) > 0.01 and float(node['mem_usage_rate']) > 0.01:
                if node['node_name'] == 'k8snode1':
                    minn_cpu[0] = min(minn_cpu[0], float(node['cpu_usage_rate']))
                    minn_mem[0] = min(minn_mem[0], float(node['mem_usage_rate']))
                elif node['node_name'] == 'k8snode2':
                    minn_cpu[1] = min(minn_cpu[1], float(node['cpu_usage_rate']))
                    minn_mem[1] = min(minn_mem[1], float(node['mem_usage_rate']))
                elif node['node_name'] == 'k8snode3':
                    minn_cpu[2] = min(minn_cpu[2], float(node['cpu_usage_rate']))
                    minn_mem[2] = min(minn_mem[2], float(node['mem_usage_rate']))
                elif node['node_name'] == 'k8snode4':
                    minn_cpu[3] = min(minn_cpu[3], float(node['cpu_usage_rate']))
                    minn_mem[3] = min(minn_mem[3], float(node['mem_usage_rate']))
                elif node['node_name'] == 'k8snode5':
                    minn_cpu[4] = min(minn_cpu[4], float(node['cpu_usage_rate']))
                    minn_mem[4] = min(minn_mem[4], float(node['mem_usage_rate']))
                elif node['node_name'] == 'k8snode6':
                    minn_cpu[5] = min(minn_cpu[5], float(node['cpu_usage_rate']))
                    minn_mem[5] = min(minn_mem[5], float(node['mem_usage_rate']))

    # sum_cpu = 600 - sum(minn_cpu)
    # sum_mem = 600 - sum(minn_mem)
    print(minn_cpu, minn_mem)
    for file in file_list:
        if not os.path.isfile(os.path.join(dir, file)):
            continue
        json_data = json.load(open(os.path.join(dir, file), 'r'))
        if ft <= float(json_data['timestamp']) <= et:
            t += 1
            nodes = json_data['nodes_state']
            tmpfogcpu = 0.
            tmpfogmem = 0.
            workload_cpu = []
            workload_mem = []

            for node in nodes:
                # workload_cpu.append(energy(float(node['cpu_usage_rate'])))
                if float(node['cpu_usage_rate']) > 0.01 and float(node['mem_usage_rate']) > 0.01:
                    # print(node['node_name'], float(node['cpu_usage_rate']), float(node['mem_usage_rate']))
                    if node['node_name'] == 'k8snode1':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 - minn_cpu[0]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[0]))
                    elif node['node_name'] == 'k8snode2':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 - minn_cpu[1]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[1]))
                    elif node['node_name'] == 'k8snode3':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 -  minn_cpu[2]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[2]))
                    elif node['node_name'] == 'k8snode4':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 - minn_cpu[3]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[3]))
                    elif node['node_name'] == 'k8snode5':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 - minn_cpu[4]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[4]))
                    elif node['node_name'] == 'k8snode6':
                        workload_cpu.append(energy(float(node['cpu_usage_rate']), 100 -  minn_cpu[5]))
                        workload_mem.append((float(node['mem_usage_rate']) - minn_mem[5]))
            #         print(workload_mem, workload_cpu)
            # print(workload_mem, workload_cpu)
            cpu_work += sum(workload_cpu)
            mem_work += sum(workload_mem)
    # print(cpu_work / t, mem_work / t, (cpu_work / t + mem_work / t) / 2)
    print("energy:", cpu_work / cnt * 105 / 1e6, "MJ", mem_work, cpu_work + mem_work)

def load_balance(dir):
    file_list = os.listdir(dir)
    NodeCapacity ={
        "k8snode1": 97,
        "k8snode2": 56,
        "k8snode3": 67,
        "k8snode4": 31,
        "k8snode5": 55,
        "k8snode6": 47,
    }
    summ = 0
    for k, v in NodeCapacity.items():
        summ += v

    for k in NodeCapacity.keys():
        NodeCapacity[k] /= summ
    node_cnt = {
        "k8snode1": 0,
        "k8snode2": 0,
        "k8snode3": 0,
        "k8snode4": 0,
        "k8snode5": 0,
        "k8snode6": 0,
    }
    for file in file_list:
        if not os.path.isfile(os.path.join(dir, file)):
            continue
        json_data = json.load(open(os.path.join(dir, file), 'r'))
        decs = json_data['decision']
        nodes = json_data["task_dag"]["nodes"]
        nodedir = dict()

        for node in nodes:
            nodedir[node["id"]] = float(node["loss_rate"]) * float(node["cpu"]) * float(json_data["cpu_avg"])

        for dec in decs:
            if dec["nodeName"] == 'k8snode1':
                node_cnt["k8snode1"] += nodedir[dec["id"]]
            elif dec["nodeName"] == 'k8snode2':
                node_cnt["k8snode2"] += nodedir[dec["id"]]
            elif dec["nodeName"] == 'k8snode3':
                node_cnt["k8snode3"] += nodedir[dec["id"]]
            elif dec["nodeName"] == 'k8snode4':
                node_cnt["k8snode4"] += nodedir[dec["id"]]
            elif dec["nodeName"] == 'k8snode5':
                node_cnt["k8snode5"] += nodedir[dec["id"]]
            elif dec["nodeName"] == 'k8snode6':
                node_cnt["k8snode6"] += nodedir[dec["id"]]
    summ = 0
    for k, v in node_cnt.items():
        summ += v
    for k in node_cnt.keys():
        node_cnt[k] /= summ
    for k, v in NodeCapacity.items():
        node_cnt[k] /= NodeCapacity[k]
    arr = [v for k, v in node_cnt.items()]
    a = np.std(np.array(arr))
    print(arr)
    print(a)

import torch
from dag import early_time, latest_time

def new_timerate(jsondata):
    nodes = jsondata["task_dag"]["nodes"]
    node_att = []
    node_names =[]
    for node in nodes:
        node_att.append(float(node['run_time']))
        node_names.append(node['id'])
    ed = [[], []]
    edges = json_data["task_dag"]["edges"]
    leave_node = node_names.copy()
    for edge in edges:
        ed[0].append(node_names.index(edge["source"]))
        ed[1].append(node_names.index(edge["target"]))
        if edge["target"] in leave_node:
            leave_node.pop(leave_node.index(edge["target"]))
    leave_time = []
    for node in leave_node:
        for dec in json_data["decision"]:
            if dec["id"] == node:
                if dec["nodeName"] == "k8snode1":
                    leave_time.append(float(nodes[node_names.index(node)]['run_time'])*1.5)
                else:
                    leave_time.append(float(nodes[node_names.index(node)]['run_time']))
                break
    leave_time = max(leave_time) * 0.4
    node_att = torch.tensor(node_att)
    node_att = node_att.unsqueeze(-1)
    ed = torch.tensor(ed)
    et = early_time()
    lt = latest_time()
    ett = et(ed, node_att)
    ft = ett + node_att
    ft = torch.max(ft)
    ltt = lt(ed, node_att)
    expect_run_time = ft.item()
    return expect_run_time + leave_time , expect_run_time / float(json_data["run_time_score"]) + leave_time, leave_time


if __name__ == '__main__':
    AL = "LLM_KG1"
    nodenum = 6
    lamda = 11
    theta = 0.7
    sample_cnt = 9
    dec_score = 0.
    run_score = 0.
    score = 0.
    
    mint = 1e18
    maxt = 0
    subtask_cnt = 0
    run_vec = []
    max_runtime = 0.
    min_runtime = 100.
    ltavg = 0
    for i in range(105):
        try:
            with open(f'/home/user9/newd/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/ablation/{AL}/tasks/task_{i}.json', 'r') as f:
                json_data = json.load(f)
            exp, real, leave_t= new_timerate(json_data)
            ltavg += leave_t
            dec_score += float(json_data['decision_score'])
            run_score += real / exp
            # run_score += float(json_data['run_time_score'])
            run_vec.append(float(json_data['run_time_score']))
            score += float(json_data['score'])
            cnt += 1
            mint = min(mint, float(json_data['timestamp']))
            maxt = max(maxt, float(json_data['timestamp']) + 10 / float(json_data["run_time_score"]))
            subtask_cnt += len(json_data["task_dag"]["nodes"])
            for node in json_data["task_dag"]["nodes"]:
                max_runtime = max(max_runtime, float(node["run_time"]))
                min_runtime = min(min_runtime, float(node["run_time"]))
        except:
            pass
    dec_score /= cnt
    run_score /= cnt
    print("max_runtime:", max_runtime, min_runtime)
    print(ltavg / cnt)
    print(cnt)
    print("rate:", dec_score, "timerate:", run_score, dec_score * run_score, score/ cnt, 0.3 * dec_score + 0.7 * run_score)
    print(np.std(np.array(run_vec)))
    # print((maxt - mint) / cnt)
    env_score(f'/home/user9/newd/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/ablation/{AL}/cluster',
              mint, maxt)
    # load_balance(f'/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/drs-scheduler/myenv/expDataCollect/{AL}/{lamda}/tasks')


