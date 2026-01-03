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
from std_msgs.msg import String

NODE_PATH = os.path.join(NODES_PATH, 'buzzer_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('buzzer_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['buzzer_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_pattern():
    time.sleep(0.2)
    from experiments.mock.rospy import bus
    bus.publish('/buzzer_cmd', String("pattern:short,long,short"))
    time.sleep(0.15)
    bus.publish('/buzzer_cmd', String("beep:0.1"))

def main():
    mod, t = load_and_start(NODE_PATH)
    time.sleep(0.5)  # 给节点初始化时间
    pub_thread = threading.Thread(target=publish_pattern, daemon=True)
    pub_thread.start()
    try:
        time.sleep(2.0)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


