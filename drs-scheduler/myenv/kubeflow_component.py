import random

import networkx
from kfp import dsl, compiler, Client


def create_custom_component(cpu, mem, disk, t):
    @dsl.container_component
    def custom_component():
        return dsl.ContainerSpec(
            image='10.154.22.10:5000/mystress',
            command=['stress.sh'],
            args=[
                f'{cpu}', f'{mem}', f'{disk}', f'{t}'
            ]
        )
    return custom_component

def create_pipeline(name, dag:networkx.DiGraph):
    node_component = dict()
    for node in dag.nodes:
        tmp_component = create_custom_component(dag.nodes[node]['cpu'], dag.nodes[node]['memory'], dag.nodes[node]['disk'], dag.nodes[node]['t'])
        if 'nodeName' in dag.nodes[node].keys():
            tmp_component.component_spec.name = node + '_' + dag.nodes[node]['nodeName']
        else:
            tmp_component.component_spec.name = node
        node_component[node] = tmp_component
    print(name, type(name))
    @dsl.pipeline(name=name)
    def cumstom_pipeline():
        step_dict = dict()
        for node in dag.nodes:
            step = node_component[node]()
            # step = step.set_cpu_request(f'0m')
            # step = step.set_memory_request(f'0M')
            step = step.set_retry(1000)
            step.add_node_selector_constraint
            step_dict[node] = step
        for u,v in dag.edges:
            step_dict[v] = step_dict[v].after(step_dict[u])
    return cumstom_pipeline

if __name__ == '__main__':
    dag = networkx.DiGraph()
    dag.add_nodes_from([f'task{i}' for i in range(2)])
    for u in dag.nodes:
        for v in dag.nodes:
            if u != v:
                if not networkx.has_path(dag, v, u) and random.random() < 0.5:
                    dag.add_edge(u, v)

    for node in dag.nodes:
        dag.nodes[node]['cpu'] = random.randint(1, 10)
        dag.nodes[node]['memory'] = random.randint(1, 10)
        dag.nodes[node]['disk'] = random.randint(1, 10)
        dag.nodes[node]['t'] = random.randint(1, 10)

    pipe = create_pipeline('pipeline', dag)
    client = Client(host='http://10.154.22.10:30080', namespace='workload')
    res = client.create_run_from_pipeline_func(pipe)
    res = res.wait_for_run_completion()
    print(res.created_at, res.finished_at, res.state)
    print((res.finished_at - res.created_at).total_seconds())
    # compiler.Compiler().compile(pipe, 'test.yaml')
    pass