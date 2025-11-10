from typing import List, Dict
class KG:
    def __init__(self):
        self.kg:List[Dict[str, str]] = []
        """
        知识图谱的三元组格式：
        {
            "head": "k8snode1不可故障",
            "relation": "作为",
            "tail": "最后调度选择"
        }
        """

    def get_entity(self) -> List[str]:
        entities = []
        for tp in self.kg:
            entities.append(tp['head'])
        return entities

    def get_sub_kg(self, entities:List[str]) -> List[Dict[str, str]]:
        relation = []
        for tp in self.kg:
            if tp['head'] in entities:
                relation.append(tp)
        return relation

    def get_KG(self):
        return self.kg

    def clean(self):
        self.kg = []

    def add_relation(self, relation:Dict[str, str]):
        self.kg.append(relation)