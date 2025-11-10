from kubeflow_component import create_pipeline
import networkx as nx
import random
from predict import Runtime
from kfp import Client
def test(idx):
    dag = nx.DiGraph()
    dag.add_nodes_from([f'task_{idx}_{i}' for i in range(10)])

    for i in dag.nodes():
        for j in dag.nodes():
            if i != j and not nx.has_path(dag, j, i) and random.uniform(0, 1) < 0.5:
                dag.add_edge(i, j)

    for node in dag.nodes():
        cpu = int(random.uniform(1, 30))
        memory = int(random.uniform(1, 4))
        disk = int(random.uniform(1, 3))
        t = int(random.uniform(1, 1000))
        run = Runtime()
        run_time = run.predict([[cpu, memory, disk, t]])

        dag.nodes[node]['cpu'] = cpu
        dag.nodes[node]['memory'] = memory
        dag.nodes[node]['disk'] = disk
        dag.nodes[node]['t'] = t
        dag.nodes[node]['run_time'] = float(run_time[0])
        dag.nodes[node]['filein'] = float(disk / run_time[0] * 0.6 * (1 << 20))
        dag.nodes[node]['fileout'] = float(disk / run_time[0] * 0.4 * (1 << 20))
    print(idx, "created dag")
    pipe = create_pipeline(name=f'task_{i}', dag=dag)
    print(i, 'created pipeline')
    client = Client(host='http://10.154.22.10:30080', namespace='workload')

    res = client.create_run_from_pipeline_func(pipe)
    print(idx, "created")

if __name__ == '__main__':
    import threading
    import time
    for i in range(10):
        print(i, 'thread start')
        t = random.uniform(1, 20)
        time.sleep(t)
        th = threading.Thread(target=test, args=(i,))
        th.start()