#!/usr/bin/env python3
import os
import sys
import time
import math

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
sys.path.insert(0, COMMON_MOCK)

import rospy
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist

SAFE_DISTANCE = 0.5  # 米

class ObstacleAvoidance:
    def __init__(self):
        rospy.init_node('obstacle_avoidance')
        rospy.Subscriber('/scan', LaserScan, self.scan_cb)
        self.pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
        rospy.loginfo("Obstacle avoidance node started")

    def scan_cb(self, scan):
        # 在前方 +- 30 度中找到最小范围
        n = len(scan.ranges)
        mid = n // 2
        window = int(min(n, max(1, n * 30 // 360)))
        min_r = min([r for r in scan.ranges[mid - window: mid + window] if r > 0] + [float('inf')])
        cmd = Twist()
        if min_r < SAFE_DISTANCE:
            # 障碍物太近：原地旋转
            cmd.linear.x = -0.05
            cmd.angular.z = 0.8
            rospy.loginfo("Obstacle detected at %.2fm, avoiding", min_r)
        else:
            # 前进
            cmd.linear.x = 0.2
            cmd.angular.z = 0.0
            rospy.loginfo("Path clear, moving forward (min_r=%.2f)", min_r)
        self.pub.publish(cmd)

def main():
    node = ObstacleAvoidance()
    rospy.spin()

if __name__ == '__main__':
    main()


