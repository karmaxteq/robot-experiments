#!/usr/bin/env python3
import os
import sys
import time
import threading
import importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')
NODES_PATH = os.path.join(HERE, 'nodes')

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import Int16

NODE_PATH = os.path.join(NODES_PATH, 'cmdvel_bridge_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('cmdvel_bridge_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['cmdvel_bridge_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def echo_left(msg):
    print('/left_wheel_speed:', msg)

def echo_right(msg):
    print('/right_wheel_speed:', msg)

def publish_cmds():
    from experiments.mock.rospy import bus
    time.sleep(0.2)
    tw = Twist()
    tw.linear.x = 0.3
    tw.angular.z = 0.0
    bus.publish('/cmd_vel', tw)
    time.sleep(0.3)
    tw.linear.x = 0.0
    tw.angular.z = 0.8
    bus.publish('/cmd_vel', tw)
    time.sleep(0.3)

def main():
    mod, t = load_and_start(NODE_PATH)
    # 订阅左/右以回显值
    left_values = []
    right_values = []

    def left_callback(msg):
        left_values.append(msg.data)
        print(f'/left_wheel_speed: {msg.data}')

    def right_callback(msg):
        right_values.append(msg.data)
        print(f'/right_wheel_speed: {msg.data}')

    from experiments.mock.rospy import bus
    bus.subscribe('/left_wheel_speed', left_callback)
    bus.subscribe('/right_wheel_speed', right_callback)
    pub_thread = threading.Thread(target=publish_cmds, daemon=True)
    pub_thread.start()
    try:
        time.sleep(2.0)  # 增加等待时间
    except KeyboardInterrupt:
        pass
    print(f"命令速度演示完成 - 左值：{left_values}，右值：{right_values}")
    time.sleep(0.1)

if __name__ == '__main__':
    main()


