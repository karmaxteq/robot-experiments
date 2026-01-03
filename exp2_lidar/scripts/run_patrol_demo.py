#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

from experiments.mock.std_msgs.msg import String
from experiments.mock import rospy

def publish_goals(goals, delay=1.0):
    time.sleep(0.2)
    for g in goals:
        rospy.bus.publish('/goal', String(g))
        rospy.loginfo("Patrol: published goal %s", g)
        time.sleep(delay)

def main():
    # 简单的巡逻目标序列 (x,y)
    goals = ["1.0,0.0", "0.0,1.0", "-1.0,0.0", "0.0,-1.0"]
    t = threading.Thread(target=publish_goals, args=(goals,2.0), daemon=True)
    t.start()
    try:
        time.sleep(10.0)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


