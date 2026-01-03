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
from std_msgs.msg import Int16

NODE_PATH = os.path.join(NODES_PATH, 'serial_servo_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('serial_servo_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['serial_servo_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_angles():
    from experiments.mock.rospy import bus
    time.sleep(0.2)
    bus.publish('/serial_servo/angle', Int16(60))
    time.sleep(0.3)
    bus.publish('/serial_servo/angle', Int16(120))
    time.sleep(0.3)

def main():
    mod, t = load_and_start(NODE_PATH)
    pub_thread = threading.Thread(target=publish_angles, daemon=True)
    pub_thread.start()
    try:
        time.sleep(2.0)  # 增加等待时间
    except KeyboardInterrupt:
        pass
    # 尝试打印写入模拟串口的内容 (如果可用)
    try:
        ser = sys.modules.get('serial_servo_node').ser
        if hasattr(ser, 'written'):
            print("写入串口：", ser.written)
    except Exception as e:
        print("无法访问串口数据：", e)
    print("串口舵机演示完成")
    time.sleep(0.1)

if __name__ == '__main__':
    main()


