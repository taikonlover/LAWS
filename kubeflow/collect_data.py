import csv

from component import create_custom_component
from kfp import dsl, Client
import random
import os
from predict import Runtime


runtime = Runtime()

def create_pipeline(cpu, memory, disk, t):
    component = create_custom_component(cpu, memory, disk, t)
    @dsl.pipeline(
    )
    def pipeline():
        component()
    return pipeline

def sample(id):
    # with open(f'./data2/data{id}_{0}.csv', 'w') as f:
    #     csvwriter = csv.writer(f)
    #     csvwriter.writerow(['cpu','memory','disk','t','run_time'])
    #     f.flush()
    #     os.fsync(f.fileno())
    i = 0
    run_tot = 0
    while i < 10:
        # cpu = int(random.uniform(1, 100))
        # memory = int(random.uniform(1, 8))
        # disk = 0
        # t = int(random.uniform(1, 100000))
        cpu = 1
        memory = 1
        disk = 0
        t = 20000
        pip = create_pipeline(cpu, memory, disk, t)

        client = Client(host='http://10.154.22.10:30080', namespace='workload')
        res = client.create_run_from_pipeline_func(pip)
        run_info = res.wait_for_run_completion()
        print(id, i)
        if run_info.state == 'SUCCEEDED':
            run_time = (run_info.finished_at - run_info.created_at).total_seconds()
            # pre = runtime.predict([[cpu, memory, t]])
            # print(i, pre)
            # with open("./free.csv", "a") as f:
            #     f.write(str(run_time) + "\n")
            print(run_time)
            run_tot += run_time
            # with open(f'./data3/data{id}_{i // 100}.csv', 'a') as f:
            #     csvwriter = csv.writer(f)
            #     csvwriter.writerow([cpu, memory, disk, t, run_time])
            #     f.flush()
            #     os.fsync(f.fileno())
            # if i % 100 == 99:
            #     with open(f'./data3/data{id}_{(i + 1) // 100}.csv', 'w') as f:
            #         csvwriter = csv.writer(f)
            #         csvwriter.writerow(['cpu', 'memory', 'disk', 't', 'run_time'])
            #         f.flush()
            #         os.fsync(f.fileno())
        else:
            i -= 1

        client.delete_run(res.run_id)
        i += 1

    print("avg:", run_tot / 10)


if __name__ == "__main__":
    from pandas import DataFrame
    from threading import Thread
    th = []
    for i in range(100):
        sample(i)
    #     thread.start()
    #
    # for thread in th:
    #     thread.join()