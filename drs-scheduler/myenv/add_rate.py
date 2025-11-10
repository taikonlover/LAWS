from typing import List, Dict
import json

import torch
from dag import latest_time, early_time
def get_time_rate(nodes:List[Dict], edge:List[Dict])-> List[float]:
    id = [item['id'] for item in nodes]
    nodeatt = [int(item['run_time']) for item in nodes]
    nodeatt = torch.tensor(nodeatt).unsqueeze(-1)
    ed = [[], []]
    for item in edge:
        a = id.index(item['source'])
        b = id.index(item['target'])
        ed[0].append(a)
        ed[1].append(b)
    ed = torch.tensor(ed)
    et = early_time()
    lt = latest_time()
    ett = et(ed, nodeatt)
    ft = ett + nodeatt
    ft = torch.max(ft)
    ltt = lt(ed, nodeatt)
    ft = torch.full_like(ett, ft.item())
    freet = ft - ett - ltt
    rate = nodeatt / freet
    rate = rate.tolist()
    return rate

if __name__ == "__main__":
    with open('k8s_sch_log3/task_0', 'r') as f:
        json_data = json.load(f)
        dag = json_data["task_dag"]
        nodes = dag["nodes"]
        ed = dag["edges"]
        print(get_time_rate(nodes, ed))