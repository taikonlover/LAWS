import subprocess
import queue
import time
import threading
import socket
from prettytable import PrettyTable
import requests
from prometheus_client.parser  import text_string_to_metric_families
from kubernetes import client, config
avgtime = 2

class MonitorThread(threading.Thread):
    def __init__(self, name, func):
        threading.Thread.__init__(self)
        self.name = name
        self.func = func

    def run(self):
        print('[INFO] Start the {} thread...'.format(self.name))
        self.func()
        print('[INFO] Exit the {} thread!'.format(self.name))

def _parse_cpu_quantity(cpu_str: str) -> float:
    """解析 Kubernetes CPU 容量声明（兼容 '500m' 或 '2' 格式）"""
    if cpu_str.endswith('m'):
        return int(cpu_str[:-1]) / 1000
    return float(cpu_str)

def _parse_mem_quantity(cpu_str: str) -> float:
    """解析 Kubernetes CPU 容量声明（兼容 '500m' 或 '2' 格式）"""
    if cpu_str.endswith('Ki'):
        return int(cpu_str[:-2])
    return float(cpu_str)

class node_monitor:
    def __init__(self, ip, node_name):
        self.url = f'http://{ip}:9100/metrics'
        self.node_name = node_name
        self.cpu_q = queue.Queue(maxsize = 10)
        self.mem_q = queue.Queue(maxsize = 10)
        self.net_q = queue.Queue(maxsize = 10)
        self.io_q = queue.Queue(maxsize = 10)
        self.cpu_thread = MonitorThread("CPU-Monitor", self.cpuQueue)
        self.mem_thread = MonitorThread("Memory-Monitor", self.memQueue)
        self.net_thread = MonitorThread("Network-Monitor", self.netQueue)
        self.io_thread = MonitorThread("IO-Monitor", self.ioQueue)

        self.cpu = dict()
        self.last_in = 0.0
        self.last_out = 0.0
        self.last_time = 0.0
        self.last_in, self.last_out, self.last_time = self.getNetUsage()

        self.last_IO_in = 0.
        self.last_IO_out = 0.
        self.last_IO_time = 0.
        self.last_IO_in, self.last_IO_out, self.last_IO_time = self.getIORate()

        self.cpu_thread.start()
        self.mem_thread.start()
        self.net_thread.start()
        self.io_thread.start()
        self.monitorInit()
        pass

    def get_node_cpu_usage(self):
        """
        获取指定节点的 CPU 使用率百分比
        返回格式：{"k8snode1": "23.45%"}
        """
        # 加载 Kubernetes 配置
        config.load_kube_config()  # 生产环境改用 load_incluster_config()

        # 初始化 API 客户端
        core_api = client.CoreV1Api()
        metrics_api = client.CustomObjectsApi()

        try:
            # ===========================================
            # 步骤 1：获取节点的总 CPU 核心数
            # ===========================================
            node_info = core_api.read_node(self.node_name)
            total_cores = _parse_cpu_quantity(node_info.status.capacity['cpu'])
            # ===========================================
            # 步骤 2：获取实时 CPU 使用量（纳核）
            # ===========================================
            node_metrics = metrics_api.list_cluster_custom_object(
                group="metrics.k8s.io",
                version="v1beta1",
                plural="nodes",
                field_selector=f"metadata.name={self.node_name}"
            )
            if not node_metrics.get('items'):
                raise ValueError(f"节点 {self.node_name} 指标未采集")

            cpu_nano = int(node_metrics['items'][0]['usage']['cpu'].rstrip('n'))
            used_cores = cpu_nano / 1e9  # 转换为核心数

            # ===========================================
            # 步骤 3：计算使用率百分比
            # ===========================================
            usage_percent = (used_cores / total_cores) * 100
            return usage_percent
        except:
            pass

    def cpuQueue(self):
        while True:
            if self.cpu_q.full():
                self.cpu_q.get()
            data = self.get_node_cpu_usage()
            if data is not None:
                self.cpu_q.put(data)
            time.sleep(0.5)

    def getCpuState(self, num):
        state_list = list(self.cpu_q.queue)[-1 * num:]
        # print('[INFO] The {} latest cpu_usages are {}'.format(num, state_list))
        cpu_state = float('%.2f' % (sum(state_list) / len(state_list)))
        # print('[INFO] CPU usage: {}%'.format(cpu_state))
        return cpu_state

    def getMemUsage(self):
        """
        通过K8s Metrics API获取精确内存数据
        :param node_name: 节点名称
        :return: 内存使用字典（单位：字节）
        """
        # 加载 Kubernetes 配置
        config.load_kube_config()  # 生产环境改用 load_incluster_config()

        # 初始化 API 客户端
        core_api = client.CoreV1Api()
        metrics_api = client.CustomObjectsApi()

        try:
            # ===========================================
            # 步骤 1：获取节点的总 CPU 核心数
            # ===========================================
            node_info = core_api.read_node(self.node_name)
            total_cores = _parse_mem_quantity(node_info.status.capacity['memory'])
            # ===========================================
            # 步骤 2：获取实时 CPU 使用量（纳核）
            # ===========================================
            node_metrics = metrics_api.list_cluster_custom_object(
                group="metrics.k8s.io",
                version="v1beta1",
                plural="nodes",
                field_selector=f"metadata.name={self.node_name}"
            )
            if not node_metrics.get('items'):
                raise ValueError(f"节点 {self.node_name} 指标未采集")

            mem_usge = int(node_metrics['items'][0]['usage']['memory'].rstrip('Ki'))

            # ===========================================
            # 步骤 3：计算使用率百分比
            # ===========================================
            usage_percent = (mem_usge / total_cores) * 100
            return usage_percent
        except:
            pass

    def memQueue(self):
        while True:
            if self.mem_q.full():
                self.mem_q.get()
            data = self.getMemUsage()
            if data is not None:
                self.mem_q.put(data)

            time.sleep(0.5)

    def getMemState(self, num):
        state_list = list(self.mem_q.queue)[-1 * num:]
        # print('[INFO] The {} latest mem_usages are {}'.format(num, state_list))
        mem_state = float('%.2f' % (sum(state_list) / len(state_list)))
        # print('[INFO] Memory usage: {}%'.format(mem_state))
        return mem_state

    def getNetUsage(self):
        response = requests.get(self.url)
        response.raise_for_status()   # 检查请求是否成功
        metrics_data = response.text
        now_out = 0
        now_in = 0
        now = time.time()
        for family in text_string_to_metric_families(metrics_data):
            # print(family.name)
            if family.name == 'node_network_transmit_bytes':
                for sample in family.samples:
                    if sample.name == 'node_network_transmit_bytes_total':
                        now_out += sample.value
        for family in text_string_to_metric_families(metrics_data):
            if family.name == 'node_network_receive_bytes':
                for sample in family.samples:
                    if sample.name == 'node_network_receive_bytes_total':
                        now_in += sample.value
        return now_in, now_out, now

    def netQueue(self):
        while True:
            if self.net_q.full():
                self.net_q.get()
            n_in, n_out, n = self.getNetUsage()
            if n_in is None or n_out is None or n is None:
                continue

            recv = float('%.2f' % ((n_in - self.last_in) / (n - self.last_time) / 1024))
            tran = float('%.2f' % ((n_out - self.last_out) / (n - self.last_time) / 1024))
            self.net_q.put([recv, tran])
            self.last_in = n_in
            self.last_out = n_out
            self.last_time = n
            time.sleep(0.5)

    def getNetState(self, num):
        state_list = list(self.net_q.queue)[-1 * num:]
        in_states = []
        out_states = []
        for s in state_list:
            in_states.append(s[0])
            out_states.append(s[1])
        in_state = float('%.2f' % (sum(in_states) / len(in_states)))
        out_state = float('%.2f' % (sum(out_states) / len(out_states)))
        return in_state, out_state

    def getIORate(self):
        response = requests.get(self.url)
        response.raise_for_status()   # 检查请求是否成功
        metrics_data = response.text
        now_read = 0
        now_w = 0
        now = time.time()
        for family in text_string_to_metric_families(metrics_data):
            # print(family.name)
            if family.name == 'node_disk_read_bytes':
                for sample in family.samples:
                    if sample.name == 'node_disk_read_bytes_total':
                        now_read += sample.value
        for family in text_string_to_metric_families(metrics_data):
            if family.name == 'node_disk_written_bytes':
                for sample in family.samples:
                    if sample.name == 'node_disk_written_bytes_total':
                        now_w += sample.value
        return now_read, now_w, now

    def ioQueue(self):
        while True:
            if self.io_q.full():
                self.io_q.get()
            n_in, n_out, n = self.getIORate()
            if n_in is None or n_out is None or n is None:
                continue

            recv = float('%.2f' % ((n_in - self.last_IO_in) / (n - self.last_IO_time) / 1024))
            tran = float('%.2f' % ((n_out - self.last_IO_out) / (n - self.last_IO_time) / 1024))
            self.io_q.put([recv, tran])
            self.last_IO_in = n_in
            self.last_IO_out = n_out
            self.last_IO_time = n
            time.sleep(0.5)

    def getIOState(self, num):
        state_list = list(self.io_q.queue)[-1 * num:]
        read_states = []
        write_states = []
        for s in state_list:
            read_states.append(s[0])
            write_states.append(s[1])
        read_state = float('%.2f' % (sum(read_states) / len(read_states)))
        write_state = float('%.2f' % (sum(write_states) / len(write_states)))
        # print('[INFO] Read rate: {}K/s'.format(read_state))
        # print('[INFO] Write rate: {}K/s'.format(write_state))
        return read_state, write_state

    def getState(self):
        """
        返回节点的资源利用情况
        :return: (cpu, mem, Net_in, Net_out, disk_read, disk_write)
        """
        cpu_state = self.getCpuState(avgtime)
        mem_state = self.getMemState(avgtime)
        in_state, out_state = self.getNetState(avgtime)
        read_state, write_state = self.getIOState(avgtime)
        table = PrettyTable(["CPU Usage", "Memory Usage", "Traffic In", "Tranffic Out", "Read Rate", "Write Rate"])
        table.add_row(["{}%".format(cpu_state), "{}%".format(mem_state), "{}KB/s".format(in_state), "{}KB/s".format(out_state), "{}KB/s".format(read_state), "{}KB/s".format(write_state)])
        return cpu_state, mem_state, in_state, out_state, read_state, write_state

    def monitorInit(self):
        print('[INFO] Waiting for monitor initialization...')
        while(self.cpu_q.qsize() < avgtime or self.mem_q.qsize() < avgtime or self.net_q.qsize() < avgtime or self.io_q.qsize() < avgtime):
            time.sleep(1)
        print('[INFO] Monitor initialize over!')
        return



if __name__ == "__main__":
    node_M = node_monitor('10.152.93.145', 'k8snode1')
    while True:
        print("-------------------------------------")
        print("node_state", node_M.getState())
        time.sleep(1)