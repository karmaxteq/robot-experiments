#!/usr/bin/env python3
import os
import sys
import time
import threading
import importlib.util
import math

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
NODES_PATH = os.path.join(HERE, 'nodes')

sys.path.insert(0, COMMON_MOCK)

import rospy
from sensor_msgs.msg import LaserScan

NODE_PATH = os.path.join(NODES_PATH, 'gmapping_demo.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('gmapping_demo', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['gmapping_demo'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_scans():
    time.sleep(0.2)
    # 发布简单的假扫描：前方障碍物在 1.0m 处
    for k in range(12):
        ranges = [5.0]*360
        # 将前方弧度 10 度设置为 1.0m
        for i in range(175,186):
            ranges[i%360] = 1.0
        scan = LaserScan(ranges=ranges, angle_min=0.0, angle_max=2*math.pi, angle_increment=2*math.pi/360)
        rospy.bus.publish('/scan', scan)
        time.sleep(0.1)

def main():
    mod, t = load_and_start(NODE_PATH)
    pub_thread = threading.Thread(target=publish_scans, daemon=True)
    pub_thread.start()
    try:
        time.sleep(2.0)
    except KeyboardInterrupt:
        pass
    rospy.shutdown()

if __name__ == '__main__':
    main()


