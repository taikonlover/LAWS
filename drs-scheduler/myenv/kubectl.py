from kubernetes import client, config

# 加载集群配置（示例为集群内配置）
config.load_kube_config()   # 或 config.load_kube_config()

appv1 = client.AppsV1Api()

deployment = appv1.read_namespaced_deployment(
                    name='fault-k8snode2',
                    namespace='kube-system',
                )

# 修改副本数
deployment.spec.replicas = 0

# 更新Deployment
appv1.patch_namespaced_deployment(
    name='fault-k8snode2',
    namespace='kube-system',
    body=deployment
)

# v1 = client.CoreV1Api()
# pod_name = "my-pipeline-jrb8c-system-dag-driver-2056870477"
# namespace = "kubeflow"
#
#
# def remove_node_label(node_name, label_key):
#     # 构造JSON Patch请求体
#     patch_body = {
#         "metadata": {
#             "labels": {
#                 'fault': 'True'  # 设置为None表示删除该键
#             }
#         }
#     }
#
#     # 调用API更新节点标签
#     v1.patch_node(node_name, patch_body)
#
#
# # 示例：删除节点node-1的env标签
# # remove_node_label("k8snode6", "env")
# # import time
# # while True:
# #     for i in range(2, 6):
# #         no = v1.read_pod(f'k8snode{i}')
# #         try:
# #             print(f'k8snode{i} fault',no.metadata.labels['fault'])
# #         except:
# #             pass
# #
# #
# #     print("-----------------------")
# #     time.sleep(30)
#
# # # 获取Pod对象
# pod_list = v1.list_namespaced_pod(namespace=namespace)
#
# for pod in pod_list.items:
#     if 'task' in pod.metadata.name:
#         try:
#             v1.delete_namespaced_pod(pod.metadata.name, namespace=namespace)
#             print(f"{pod.metadata.name} deleted")
#         except:
#             pass