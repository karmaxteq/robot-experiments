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
from std_msgs.msg import String
from geometry_msgs.msg import Twist

NODE_FILES = [
    os.path.join(NODES_PATH, 'gmapping_demo.py'),
    os.path.join(NODES_PATH, 'costmap_node.py'),
    os.path.join(NODES_PATH, 'global_planner.py'),
    os.path.join(NODES_PATH, 'local_planner_node.py'),
    os.path.join(NODES_PATH, 'dwa_local_planner.py'),
    os.path.join(NODES_PATH, 'obstacle_avoidance_node.py'),
    os.path.join(NODES_PATH, 'scan_follower.py'),
]

def load_node(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_sequence():
    time.sleep(0.2)
    # 发布一系列扫描来测试 gmapping/costmap 和规划器
    for _ in range(4):
        scan = LaserScan(ranges=[5.0] * 360, angle_min=0.0, angle_max=2 * math.pi, angle_increment=2 * math.pi / 360)
        rospy.bus.publish('/scan', scan)
        time.sleep(0.15)
    # 发布前方近距离障碍物
    ranges = [5.0] * 360
    for i in range(175, 186):
        ranges[i % 360] = 0.3
    scan = LaserScan(ranges=ranges, angle_min=0.0, angle_max=2 * math.pi, angle_increment=2 * math.pi / 360)
    rospy.bus.publish('/scan', scan)
    time.sleep(0.3)
    # 再次清除
    for _ in range(4):
        scan = LaserScan(ranges=[5.0] * 360, angle_min=0.0, angle_max=2 * math.pi, angle_increment=2 * math.pi / 360)
        rospy.bus.publish('/scan', scan)
        time.sleep(0.15)
    # 发布一个模拟目标（简单的字符串 "x,y"）
    rospy.bus.publish('/goal', String("1.0,0.0"))

def main():
    mods = {}
    threads = []
    # 启动所有演示节点
    for path in NODE_FILES:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            mod, t = load_node(path, name)
            mods[name] = mod
            threads.append(t)
            time.sleep(0.08)
        except Exception as e:
            print("Failed to load", path, e)
    # 订阅 cmd_vel 和 global_plan 以便观察
    rospy.Subscriber('/cmd_vel', Twist, lambda m: print('cmd_vel', getattr(m, 'linear', None)))
    rospy.Subscriber('/global_plan', String, lambda m: print('global_plan', getattr(m, 'data', None)))
    pub_thread = threading.Thread(target=publish_sequence, daemon=True)
    pub_thread.start()
    try:
        time.sleep(3.0)
    except KeyboardInterrupt:
        pass
    rospy.shutdown()

if __name__ == '__main__':
    main()


