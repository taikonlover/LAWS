import random

import networkx as nx
import torch
import torch_geometric as pyg
from torch import Tensor
from torch.xpu import device


class early_time(pyg.nn.MessagePassing ):
    def __init__(self):
        super(early_time, self).__init__(aggr='max', flow='source_to_target')

    def forward(self, edges, node_att:Tensor):
        if len(edges[0]) == 0:
            return torch.zeros_like(node_att)
        w = node_att[edges[0]]
        t = torch.zeros([node_att.shape[0], 1])
        t1 = self.propagate(edges, x = t, weight = w)
        t = torch.where(t1 > t, 1, 0)
        t = torch.sum(t)
        while t > 0:
            t = t1
            t1 = self.propagate(edges, x = t, weight = w)
            t = torch.where(t1 > t, 1, 0)
            t = torch.sum(t)
        return t1.cpu()

    def message(self, x_j, weight) -> Tensor:
        return x_j + weight

class latest_time(pyg.nn.MessagePassing):
    def __init__(self):
        super(latest_time, self).__init__(aggr='max', flow='target_to_source')

    def forward(self, edges, node_att: Tensor):
        if len(edges[0]) == 0:
            return torch.zeros_like(node_att)
        w = node_att[edges[1]]
        t = torch.zeros([node_att.shape[0], 1])
        t1 = self.propagate(edges, x=t, weight=w)
        t = torch.where(t1 > t, 1, 0)
        t = torch.sum(t)
        while t > 0:
            t = t1
            t1 = self.propagate(edges, x=t, weight=w)
            t = torch.where(t1 > t, 1, 0)
            t = torch.sum(t)
        return t1.cpu()

    def message(self, x_j, weight) -> Tensor:
        return x_j + weight

if __name__ == '__main__':
    nodeNum = 5
    dag = nx.DiGraph()
    dag.add_nodes_from(range(nodeNum))
    for i in range(nodeNum):
        for j in range(nodeNum):
            if i != j and not nx.has_path(dag, j, i) and random.random() < 0.5:
                dag.add_edge(i, j)

    for i in range(nodeNum):
        dag.nodes[i]['t'] = random.randint(1, 10)

    ed = [[], []]
    for u, v in dag.edges():
        ed[0].append(u)
        ed[1].append(v)
    att = []
    for i in range(nodeNum):
        att.append(dag.nodes[i]['t'])
    ed = torch.tensor(ed)
    att = torch.tensor(att)
    att = att.unsqueeze(-1)
    et = latest_time()
    ett = et(ed, att)
    print(dag.edges())
    print(att)
    print(ett)