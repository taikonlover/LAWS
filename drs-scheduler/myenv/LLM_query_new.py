import sys
import time
from typing import Dict, List
import json
import requests

from prompt_template import *
from KG import KG
from kg import statege_kg
decision_prompt = None

decision_KG:KG = statege_kg

MAX_DEPTH = 2
"""
子问题划分最大深度
"""

MAX_SUB_QUESTION = 2
"""
子问题最多个数
"""

MAX_SUB_SUB_QUESTION = 1
"""
进行分解子问题的个数
"""

def LLM_ask(messages:List[Dict], json_format=False):
    """

    :param data: 集群日志
    :param task_logs: 决策记录
    :param target_task: 待调度任务
    :return:
    """
    print("message:", messages)
    url = "https://api.deepseek.com/chat/completions"
    payload = json.dumps({
        "messages": messages,
        "model": "deepseek-reasoner",
        "response_format": {
            "type": ("json_object" if json_format else "text"),
        }
    })
    headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Authorization': 'Bearer sk-6c5e91c0e50e4ac48c2d6e8f7e005f66'
    }
    # start = time.time()
    response = requests.request("POST", url, headers=headers, data=payload)
    print(response.status_code, response.text)
    if response.status_code != 200:
        LLM_ask(messages, json_format)
        return
    response = response.json()
    # end = time.time()
    # print("============================= Duration = ", end - start, "========================")
    print("response", response)
    prompt = response['choices'][0]['message']['content']
    return prompt

def extract_entity(text:str, entities:List[str]):
    prompt = formate_entity_extract_prompt(text, entities)
    ret = LLM_ask([prompt], json_format=True)
    ret = json.loads(ret)
    entities = ret['entities']
    return entities

def extract_KG(text):
    prompt = format_extract_KG_prompt(text)
    ret = LLM_ask([prompt], json_format=True)
    ret = json.loads(ret)
    KG = ret['KG']
    return KG


def get_subproblem(background:List[Dict], question:str, kgprompt:Dict):
    messages = background.copy()
    question_prompt = {
        'role': 'user',
        'content': "请回答：" + question,
    }
    messages.extend([question_prompt, kgprompt, DEVIDE_PROMPT])
    ret = LLM_ask(messages, json_format=True)
    print("ret", ret)
    ret = json.loads(ret)
    questions:List[Dict] = ret['subquestions']
    for item in questions:
        item['impact'] = float(item['impact'])
    return questions

def solve_problem(background:List[Dict], question:str, kg:KG, json_format=False, format_prompt = None, depth = 0, getsubkg = True):
    if depth == MAX_DEPTH:
        messages = background.copy()
        if getsubkg:
            ent = extract_entity(question, kg.get_entity())
            subkg = kg.get_sub_kg(ent)
            kg_prompt = format_kg_prompt(subkg)
        else:
            kg_prompt = format_kg_prompt(kg.get_KG())
        messages.append(kg_prompt)
        tmpMessage = {
            'role': 'user',
            'content': "请回答：" + question
        }
        messages.append(tmpMessage)
        if json_format:
            messages.append(format_prompt)
        return LLM_ask(messages, json_format)
    else:
        if depth == 0:
            kg_prompt = format_kg_prompt(kg.get_KG())
        else:
            ent = extract_entity(question, kg.get_entity())
            subkg = kg.get_sub_kg(ent)
            kg_prompt = format_kg_prompt(subkg)
        questions = get_subproblem(background, question, kg_prompt)
        questions.sort(key=lambda x: x['impact'], reverse=True)
        print("questions", questions)
        QandA = background.copy()
        for i in range(min(len(questions), MAX_SUB_SUB_QUESTION)):
            q = questions[i]
            ans = solve_problem(background, q['question'], kg = kg, depth = depth + 1)
            ans = {
                'role': 'assistant',
                'content': ans,
            }
            tmpMessage = {
                'role': 'user',
                'content': "请回答：" + q['question']
            }
            QandA.extend([tmpMessage, ans])
        if len(questions) > MAX_SUB_SUB_QUESTION:
            for i in range(MAX_SUB_SUB_QUESTION, MAX_SUB_QUESTION):
                q = questions[i]
                ans = solve_problem(background, q['question'], kg=kg, depth=MAX_DEPTH)
                ans = {
                    'role': 'assistant',
                    'content': ans,
                }
                tmpMessage = {
                    'role': 'user',
                    'content': "请回答：" + q['question']
                }
                QandA.extend([tmpMessage, ans])
        QandA.append(kg_prompt)
        tmpMessage = {
            'role': 'user',
            'content': "请回答：" + question
        }
        QandA.append(tmpMessage)
        if json_format:
            QandA.append(format_prompt)
        return LLM_ask(QandA, json_format=json_format)

def get_strategy(task_logs):
    global decision_prompt, decision_KG
    bg = formate_background(task_logs)
    prompt = solve_problem([bg], UPDATE_QUESTION, kg=statege_kg)
    decision_prompt = prompt
    tmpkglist = extract_KG(prompt)
    tmpkg = KG()
    for relation in tmpkglist:
        tmpkg.add_relation(relation)

    decision_KG = tmpkg

def get_decision(data, target_task):
    bg = formate_task_info(data, target_task)
    bg = [bg]
    prompt = solve_problem(bg, DECISION_QUESTION, kg=decision_KG, json_format=True, format_prompt=DECISION_FORMAT_PROMPT, depth=MAX_DEPTH, getsubkg=False)

    return prompt
