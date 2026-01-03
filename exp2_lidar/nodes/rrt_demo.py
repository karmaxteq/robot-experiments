#!/usr/bin/env python3
import os, sys, time

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
import math
import json
from experiments.mock.std_msgs.msg import String
from experiments.exp2_lidar.nodes.rrt_explorer import RRTExplorer
from experiments.mock.std_msgs.msg import String as MockString

LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)
PLANS_DIR = os.path.join(LOGS_DIR, 'plans')
os.makedirs(PLANS_DIR, exist_ok=True)

def main():
    # 启动RRT探索节点并发布测试目标以触发规划。
    rospy.init_node('rrt_demo')
    explorer = RRTExplorer()
    time.sleep(0.1)
    # 通过模拟总线发布示例目标，以便探索器接收
    try:
        rospy.bus.publish('/goal', MockString("1.0,0.0"))
        rospy.loginfo("RRT demo published test goal 1.0,0.0")
    except Exception:
        # 后备方案：直接调用 explorer.goal_cb
        try:
            explorer.goal = (1.0, 0.0)
            explorer._plan_and_publish()
        except Exception:
            pass
    # 允许一些时间进行规划
    time.sleep(0.6)
    rospy.loginfo("RRT demo finished")

if __name__ == '__main__':
    main()


