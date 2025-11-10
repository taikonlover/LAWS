import requests
from pyasn1_modules.rfc2985 import messageDigest

# from log_collect import nodes, logs

fomat = {'decisions':[{'id': '***', 'is_fog':'True/False'}]}

fomat_str = str(fomat)
"""
TODO:
修改提示词格式
"""
import json

url = "https://api.deepseek.com/chat/completions"

decision_prompt = None

def prompt_query(task_logs):
    """

    :param data: 集群日志
    :param task_logs: 决策记录
    :param target_task: 待调度任务
    :return:
    """
    global decision_prompt
    payload = json.dumps({
      "messages": [
          {
              'role': 'user',
              'content': f'下面给出的各个服务器集群状态信息中各个字段的含义如下：' + \
                         f'fault 字段为 true 表示节点正常运行，为 false 为出现故障，节点出现故障时，不可调度，不能将任务调度在这个节点。cpu_usage_rate 和 mem_usage_rate 为节点 cpu、内存的使用率用百分数表示' + \
                         f'net_in、net_out字段分别表示节点发送和接收的速率，单位为KB/s，disk_read、disk_write为磁盘的读写速率，单位为KB/s。relative_time 表示相对于任务发起的时间，在任务发起前为负数，任务发起后为正数。' + \
                         f'节点出现故障的概率近似服从威布尔分布，出现故障后恢复的概率近似服从对数正态分布，服务请求到达率服从泊松分布。除了 k8snode1, 其他节点都可能会发生故障。'
          },
          {
              'role': 'user',
              'content': f'这是过去一段时间任务执行的记录信息{task_logs}，包括各个组件的资源需求、任务执行时间，和组件之间的等待关系，并提供了任务执行前各个节点的状态和资源使用率。' + \
                        f'其中，任务中的 edges 表示，target 的组件需要等待 source 的组件执行完才能执行。' + \
                         f'score 字段是用户对任务执行结果的满意度，用户希望任务更多地在除了 k8snode1 以外节点执行，同时任务结束的结束时间接近预期时间，用户越满意，分数越高。请你从中总结让用户更加满意的调度策略'

          },
          {
              'role': 'user',
              'content': f'根据用户提供的历史记录，分析各个组件在调用图 DAG 中的地位（比如是否处于关键路径上），和对其他组件和整个任务造成的影响，同时过多的部署在 k8snode1 上会让用户不满意' + \
                         f'结合历史的决策信息和用户满意度，并分析任务执行各个节点计算资源前后的变化，找到能提供用户满意度的策略，规避可能降低用户满意度的策略。' + \
                         f'总结出让用户满意，同时能提供除了 k8snode1 外的服务器集群资源的利用率，并有利于后续任务的调度，让总体任务的运行结果也让用户满意的调度策略。' + \
                         f'最后，将策略整理成合适的表述形式，去除历史任务的特征(比如：某个任务的名称或者任务的资源需求)，使策略更加通用。'
          }
      ],
      "model": "deepseek-chat"
    })
    headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Authorization': 'Bearer sk-87fb7e40da954f8f849e6cfd3eba4e51'
    }
    response = requests.request("POST", url, headers=headers, data=payload)
    if response.status_code != 200:
        prompt_query(task_logs)
        return
    response = response.json()
    print(response)
    prompt = response['choices'][0]['message']
    decision_prompt = prompt

def decison_query(data, target_task):
    payload = json.dumps({
        "messages": [
            decision_prompt,
            {
                "role": "user",
                "content": f"这是最近各个节点是否发生故障和资源使用{str(data)}\n\n请预测未来一段时间节点的正常运行的时间和资源使用情况。" + \
                           f'节点出现故障的概率近似服从威布尔分别，出现故障后恢复的概率近似服从对数正态分布，服务请求到达率服从泊松分布。除了 k8snode1, 其他节点都可能会发生故障。'

            },
            # {
            #     'role': 'assistant',
            #     'content': f"接收用户提供的历史信息，分析节点状况变化的趋势，并反复迭代 10 次，并给出预测各个节点能正常运行的时间，和各个计算资源的使用情况"
            # },
            # {
            #     'role': 'system',
            #     'content': '提取出用户提供的历史信息，并依次对各个节点的运行状况进行建模，并给出预测结果，并检查是否否包含了各个节点各个字段的数据'
            # },
            {
                'role': 'user',
                'content': f'这是待调度的任务{target_task}, 其中，任务中的 edges 表示，target 的组件需要等待 source 的组件执行完才能执行。' #请你结合总结出的经验, 按照{fomat_str}的格式，给出决策结果'
            },
            {
                'role': 'system',
                'content': '分析目标任务的 DAG 关系特征，和各个组件的决策的影响，然后根据总结出的决策策略，给出 10 个决策方案，并分析各个决策方案的优缺点，并给出预期打分。' + \
                           f'选择其中打分最高的决策，按照指定的 json 格式输出，检查是否包含了对各个组件的决策，格式是否满足规范，去除多余输出。'
            }
        ],
        "model": "deepseek-chat",
        "response_format": {
          "type": "json_object"
        }
    })
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': 'Bearer sk-87fb7e40da954f8f849e6cfd3eba4e51'
    }
    response = requests.request("POST", url, headers=headers, data=payload)
    response = response.json()
    print(response)
    decision = response['choices'][0]['message']['content']
    decision = json.loads(decision)['decisions']

    return decision

if __name__ == '__main__':
    from log_collect import task_queue
    tasks = task_queue.sample_task()
    print(prompt_query(tasks))
# logs = logs(nodes)
# while True:
#     logs_ = logs.get_logs()
#     res = query(logs_)
#     predict = res["choices"][0]['message']['content']
#     predict = json.loads(predict)
#     print(predict)