#!/usr/bin/env python3
import sys, os, time
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
from experiments.mock import rospy

import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('topic', help='Topic to monitor (e.g., /rosmaster/motion)')
    args = parser.parse_args()

    def cb(msg):
        print('MSG:', getattr(msg, 'data', msg))

    rospy.Subscriber(args.topic, object, cb)
    print("已订阅到", args.topic, " — 监听 2 秒")
    time.sleep(2.0)

if __name__ == '__main__':
    main()


