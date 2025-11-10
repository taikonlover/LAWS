from typing import List, Dict

#####################################  划分子任务模块  ###########################################


def formate_sub_question(quetion:str):
    prompt = {'role': 'user',
          'content': quetion
    }
    return prompt

SUB_PROMPT = {
    'subquestions':[
        {
            'question':'***',
            'impact' :'(number)',
        },
    ]
}
"""
划分子任务回复格式
"""


DEVIDE_PROMPT = {
    'role': 'user',
    'content': f'请将上面所述调度决策问题划分成多个独立的子问题，根据各个子问题对当前调度任务的影响程度进行打分，并按照json格式： {str(SUB_PROMPT)} 格式输出结果。'
}

"""
划分子任务的提示词
"""



#####################################  更新调度策略模块  ###########################################

def formate_background(task_logs):
    """
    格式化阶段性集群环境的提示词
    :param task_logs:
    :return:
    """
    strategy = {
        'role': 'user',
        'content': f'下面给出的各个服务器集群状态信息中各个字段的含义如下：' + \
                 f'fault 字段为 true 表示节点正常运行，为 false 为出现故障，节点出现故障时，不可调度，不能将任务调度在这个节点。cpu_usage_rate 和 mem_usage_rate 为节点 cpu、内存的使用率用百分数表示。' + \
                 f'net_in、net_out字段分别表示节点发送和接收的速率，单位为KB/s，disk_read、disk_write为磁盘的读写速率，单位为KB/s。relative_time 表示相对于任务发起的时间，在任务发起前为负数，任务发起后为正数。' + \
                 f'组件运行分为三个步骤下载镜像，执行释放资源，其中下载进行和释放资源有磁盘读写的资源需求，过多任务需要进行磁盘读写会导致执行时间变长。' + \
                 f'节点出现故障的概率近似服从威布尔分布，出现故障后恢复的概率近似服从对数正态分布，服务请求到达率服从泊松分布。除了 k8snode1, 其他节点都可能会发生故障。' + \
                 f'这是过去一段时间任务执行的记录信息{task_logs}，包括各个组件的资源需求、任务执行时间，和组件之间的等待关系，并提供了任务执行前各个节点的状态和资源使用率。' + \
                 f'其中，任务中的 edges 表示，target 的组件需要等待 source 的组件执行完才能执行。' + \
                 f'score 字段是用户对任务执行结果的满意度，值越大表示用户越满意。**用户希望任务结束的结束时间接近预期时间**！！！。用户越满意，分数越高！！！' + \
                 f'loss_rate 字段是 允许最长的执行时间和预期时间的比值，允许最长的执行时间是指组件的实际运行实际不超过这个值不会对工作流的执行实际带来影响。**loss_rate 越大说明组件对整个工作流的影响越大**。'
                 f'如果组件集中调度到一个节点，会带来资源竞争，导致任务的执行时间变长，所以要考虑**负载均衡，充分利用计算资源**！！！' +\
                 f'待调度的任务是内存密集型任务，需要预留足够的计算资源，防止出现内存资源不足的错误'

    }
    return strategy

UPDATE_QUESTION = "请你从中总结让用户更加满意的调度策略"

# UPDATE_PROMPT = {
#     'role': 'system',
#     'content': f'根据提供的历史记录，分析各个组件在调用图 DAG 中的地位（比如是否处于关键路径上），和对其他组件和整个任务造成的影响，同时过多的部署在 k8snode1 上会让用户不满意' + \
#              f'结合历史的决策信息和用户满意度，并分析任务执行各个节点计算资源前后的变化，找到能提供用户满意度的策略，规避可能降低用户满意度的策略。' + \
#              f'总结出让用户满意，同时能提供除了 k8snode1 外的服务器集群资源的利用率，并有利于后续任务的调度，让总体任务的运行结果也让用户满意的调度策略。' + \
#              f'最后，将策略整理成合适的表述形式，去除历史任务的特征(比如：某个任务的名称或者任务的资源需求)，使策略更加通用。'
# }
# """
# 更新策略的提示词
# """



#####################################  调度任务模块  ###########################################
#修改点
DECISON_FORMAT = {'decisions':[{'id': '***', 'nodeName':'k8snode1/k8snode2/k8snode3/k8snode4/k8snode5/k8snode6'}]}
"""
调度策略的格式
"""

def formate_task_info(data, target_task):
    """
    格式化需要调度任务的提示词
    :param data:
    :param target_task:
    :return:
    """
    prompt = {
        "role": "user",
        "content": f"这是最近各个节点是否发生故障和资源使用{str(data)}\n\n请预测未来一段时间节点的正常运行的时间和资源使用情况。" + \
                   f'节点出现故障的概率近似服从威布尔分别，出现故障后恢复的概率近似服从对数正态分布，服务请求到达率服从泊松分布。除了 k8snode1, 其他节点都可能会发生故障。' + \
                   f'这是待调度的任务{target_task}, 其中，任务中的 edges 表示，target 的组件需要等待 source 的组件执行完才能执行。' + \
                   f'待调度的任务是内存密集型任务，需要预留足够的计算资源，防止出现内存资源不足的错误'
    }
    return prompt

DECISION_QUESTION = '请你输出调度决策。'

DECISION_FORMAT_PROMPT = {
    'role': 'user',
    'content': f'按照json格式：{str(DECISON_FORMAT)}输出',
}

# DECISION_PROMPT = {
#     'role': 'system',
#     'content': '分析目标任务的 DAG 关系特征，和各个组件的决策的影响，然后根据总结出的决策策略，给出 10 个决策方案，并分析各个决策方案的优缺点，并给出预期打分。' + \
#             f'选择其中打分最高的决策，按照指定输出，检查是否包含了对各个组件的决策，格式是否满足规范，去除多余输出。'
# }
# """
# 制定策略的提示词
# """


#####################################  KG 提示词模板  ###########################################


ENTITY_FORMAT = {
    'entities': ['***', '***']
}

KG_FORMAT = {
    'KG':[
        {
            "head": "***",
            "relation": "***",
            "tail": "***"
        }
    ]
}

def formate_entity_extract_prompt(text:str, entities:List[str]):
    prompt = {
        'role': 'user',
        'content': f'请识别文本 {text} 包含 {str(entities)} 的哪些实体，按照 json 格式：{str(ENTITY_FORMAT)} 返回结果。'
    }
    return prompt

def format_extract_KG_prompt(text:str):
    prompt = {
        'role': 'user',
        'content': f'请将 {text} 整理成一幅知识图谱，并以json格式：{KG_FORMAT} 的形式输出知识图谱的三元组表示。'
    }
    return prompt

def format_kg_prompt(kg:List[Dict[str, str]]):
    prompt = {
        'role': 'user',
        'content': f'相关的知识图谱的三元组表示为 {str(kg)}'
    }
    return prompt