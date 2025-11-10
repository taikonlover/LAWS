from gym import spaces, core
import socket
import numpy as np
import time
from myenv.monitor import node_monitor

class K8sEnv(core.Env):
	def __init__(self):
		self.count = 0
		self.maxCount = 100

		# env parameter
		self.viewer = None
		self.action_space = spaces.Discrete(6)
		low = np.array([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0], dtype = np.float32)
		high = np.array([100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100], dtype = np.float32)
		self.observation_space =  spaces.Box(low, high, dtype=np.float32)
		self.state = [None] * 36
		self.isDone = False

		# TCP connections
		self.Node1ip = None
		self.Node2ip = None
		self.Node3ip = None
		self.Node4ip = None
		self.Node5ip = None
		self.Node6ip = None
		self.node1_M = None
		self.node2_M = None
		self.node3_M = None
		self.node4_M = None
		self.node5_M = None
		self.node6_M = None

	def setsocks(self, IP1, IP2, IP3, IP4, IP5, IP6):
		self.Node1ip = IP1[0]
		self.Node2ip = IP2[0]
		self.Node3ip = IP3[0]
		self.Node4ip = IP4[0]
		self.Node5ip = IP5[0]
		self.Node6ip = IP6[0]

		self.node1_M = node_monitor(IP1[0], IP1[1])
		self.node2_M = node_monitor(IP2[0], IP2[1])
		self.node3_M = node_monitor(IP3[0], IP3[1])
		self.node4_M = node_monitor(IP4[0], IP4[1])
		self.node5_M = node_monitor(IP5[0], IP5[1])
		self.node6_M = node_monitor(IP6[0], IP6[1])

	def getState(self):
		# print('[INFO] First State: {}'.format(self.state))
		# state: [cpu, mem, recv, tran, read, write]
		node1_state = self.node1_M.getState()
		node2_state = self.node2_M.getState()
		node3_state = self.node3_M.getState()
		node4_state = self.node4_M.getState()
		node5_state = self.node5_M.getState()
		node6_state = self.node6_M.getState()
		# cpu  50% => 100%
		node1_state = list(node1_state)
		node2_state = list(node2_state)
		node3_state = list(node3_state)
		node4_state = list(node4_state)
		node5_state = list(node5_state)
		node6_state = list(node6_state)
		node1_state[0] = float('%.2f' % min(node1_state[0] * 4, 100))
		node2_state[0] = float('%.2f' % min(node2_state[0] * 4, 100))
		node3_state[0] = float('%.2f' % min(node3_state[0] * 4, 100))
		node4_state[0] = float('%.2f' % min(node4_state[0] * 4, 100))
		node5_state[0] = float('%.2f' % min(node5_state[0] * 4, 100))
		node6_state[0] = float('%.2f' % min(node6_state[0] * 4, 100))
		# recv tran  120KB/s => 100%
		node1_state[2] = float('%.2f' % min(node1_state[2] / 40 * 100, 100))
		node2_state[2] = float('%.2f' % min(node2_state[2] / 40 * 100, 100))
		node3_state[2] = float('%.2f' % min(node3_state[2] / 40 * 100, 100))
		node4_state[2] = float('%.2f' % min(node4_state[2] / 40 * 100, 100))
		node5_state[2] = float('%.2f' % min(node5_state[2] / 40 * 100, 100))
		node6_state[2] = float('%.2f' % min(node6_state[2] / 40 * 100, 100))
		node1_state[3] = float('%.2f' % min(node1_state[3] / 40 * 100, 100))
		node2_state[3] = float('%.2f' % min(node2_state[3] / 40 * 100, 100))
		node3_state[3] = float('%.2f' % min(node3_state[3] / 40 * 100, 100))
		node4_state[3] = float('%.2f' % min(node4_state[3] / 40 * 100, 100))
		node5_state[3] = float('%.2f' % min(node5_state[3] / 40 * 100, 100))
		node6_state[3] = float('%.2f' % min(node6_state[3] / 40 * 100, 100))
		# read write 20480KB/s => 100%
		node1_state[4] = float('%.2f' % min(node1_state[4] / 10240 * 100, 100))
		node2_state[4] = float('%.2f' % min(node2_state[4] / 10240 * 100, 100))
		node3_state[4] = float('%.2f' % min(node3_state[4] / 10240 * 100, 100))
		node4_state[4] = float('%.2f' % min(node4_state[4] / 10240 * 100, 100))
		node5_state[4] = float('%.2f' % min(node5_state[4] / 10240 * 100, 100))
		node6_state[4] = float('%.2f' % min(node6_state[4] / 10240 * 100, 100))

		node1_state[5] = float('%.2f' % min(node1_state[5] / 10240 * 100, 100))
		node2_state[5] = float('%.2f' % min(node2_state[5] / 10240 * 100, 100))
		node3_state[5] = float('%.2f' % min(node3_state[5] / 10240 * 100, 100))
		node4_state[5] = float('%.2f' % min(node4_state[5] / 10240 * 100, 100))
		node5_state[5] = float('%.2f' % min(node5_state[5] / 10240 * 100, 100))
		node6_state[5] = float('%.2f' % min(node6_state[5] / 10240 * 100, 100))
		# print('[INFO] Node1 State: {}'.format(node1_state))
		# print('[INFO] Node2 State: {}'.format(node2_state))
		# print('[INFO] Node3 State: {}'.format(node3_state))
		# print('[INFO] Node4 State: {}'.format(node4_state))
		self.state[0:6] = node1_state
		self.state[6:12] = node2_state
		self.state[12:18] = node3_state
		self.state[18:24] = node4_state
		self.state[24:30] = node5_state
		self.state[30:36] = node6_state
		# print('[INFO] Processed State: {}'.format(self.state))

	def reset(self):
		if self.state == [None] * 36:
			self.getState()
		self.isDone = False
		self.count = 0
		return np.array(self.state, dtype = np.float32)

	def step(self, action):
		self.count = self.count + 1
		print('[INFO] Start dql step {}/{}'.format(self.count, self.maxCount))

		print('[INFO] Wait for pod execution...')
		time.sleep(5)

		self.getState()
		print('[INFO] State after action: {}'.format(self.state))

		std_cpu = np.std(np.array([self.state[0], self.state[6], self.state[12], self.state[18], self.state[24], self.state[30]],dtype=np.float32))
		std_mem = np.std(np.array([self.state[1], self.state[7], self.state[13], self.state[19], self.state[25], self.state[31]],dtype=np.float32))
		std_net = np.std(np.array([self.state[2], self.state[8], self.state[14], self.state[20], self.state[26], self.state[32]],dtype=np.float32))
		std_net = std_net + np.std(np.array([self.state[3], self.state[9], self.state[15], self.state[21], self.state[27], self.state[33]],dtype=np.float32))
		std_io = np.std(np.array([self.state[4], self.state[10], self.state[16], self.state[22], self.state[28], self.state[34]],dtype=np.float32))
		std_io = std_io + np.std(np.array([self.state[5], self.state[11], self.state[17], self.state[23], self.state[29], self.state[35]],dtype=np.float32))

		reward = -1 * (std_cpu + std_mem + std_net + std_io)
		print('[INFO] Reward of this step: {}'.format(reward))
		with open("reward.log", 'a') as f:
			f.write('Action: {}, Reward: {}\n'.format(action, str(reward)))

		if self.count >= self.maxCount:
			self.isDone = True

		print('[INFO] End dql step {}/{}'.format(self.count, self.maxCount))

		return np.array(self.state, dtype = np.float32), reward, self.isDone, {}

	def render(self, mode="human"):
		pass