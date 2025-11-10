# import random
#
# from kfp import Client
#
# from log_collect import Task
# from kubeflow_component import create_pipeline
if __name__ == "__main__":
    # print("False".lower())
    import random

    alpha = random.uniform(300, 600)
    beta = random.uniform(1, 2)
    mu = random.uniform(4.5, 4.79)
    print(random.weibullvariate(alpha, beta) / 60)
    print(random.lognormvariate(mu=mu, sigma=1) / 60 )
#     task = Task()
#     for no in task.dag.nodes:
#         task.dag.nodes[no]['is_fog'] = True if random.random() < 0.5 else False
#     pipe = create_pipeline("task", task.dag)
#     client = Client(host='http://10.154.22.10:30080', namespace='workload')
#     res = client.create_run_from_pipeline_func(pipe)
