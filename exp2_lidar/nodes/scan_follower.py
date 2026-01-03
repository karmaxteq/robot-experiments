#!/usr/bin/env python3
"""
Simple scan follower node.
Subscribes to /scan and publishes /cmd_vel to approach the nearest object in a frontal sector.
"""
import math
from experiments.mock import rospy
from experiments.mock.sensor_msgs.msg import LaserScan
from experiments.mock.geometry_msgs.msg import Twist

class ScanFollower:
    def __init__(self):
        rospy.init_node('scan_follower')
        self.pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
        rospy.Subscriber('/scan', LaserScan, self.scan_cb)
        self.min_distance = 0.35  # 期望跟随距离 (m)
        self.max_forward = 0.2
        self.max_angular = 0.8
        self.sector_deg = 60  # 正面扇区宽度
        rospy.loginfo("Scan follower started")

    def scan_cb(self, scan: LaserScan):
        # 在正面扇区 +/- sector_deg/2 中找到最小范围
        try:
            angle_min = getattr(scan, 'angle_min', 0.0)
            angle_max = getattr(scan, 'angle_max', 0.0)
            ang = angle_min
            mid = (angle_min + angle_max) / 2.0
            half = math.radians(self.sector_deg) / 2.0
        except Exception:
            ang = 0.0
            mid = 0.0
            half = math.radians(self.sector_deg) / 2.0

        best_r = float('inf')
        best_ang = None
        incr = getattr(scan, 'angle_increment', 0.0)
        for r in scan.ranges:
            # 容忍 None、NaN 和 inf
            if r is None:
                ang += incr
                continue
            try:
                if not math.isfinite(r) or r <= 0.0:
                    ang += incr
                    continue
            except Exception:
                ang += incr
                continue
            if abs(ang - mid) <= half:
                if r < best_r:
                    best_r = r
                    best_ang = ang
            ang += incr

        cmd = Twist()
        if best_ang is not None and best_r != float('inf'):
            # 简单的比例控制：如果太远则接近，如果太近则后退
            error = best_r - self.min_distance
            cmd.linear.x = max(-0.05, min(self.max_forward, 0.5 * error))
            # 角速度以居中对象
            ang_err = (best_ang - mid)
            cmd.angular.z = max(-self.max_angular, min(self.max_angular, -2.0 * ang_err))
            rospy.loginfo("Follower: range=%.2f ang=%.3f -> lin=%.3f ang=%.3f", best_r, best_ang, cmd.linear.x, cmd.angular.z)
        else:
            # 没有对象：停止
            cmd.linear.x = 0.0
            cmd.angular.z = 0.0
        self.pub.publish(cmd)

def main():
    ScanFollower()
    rospy.spin()

if __name__ == '__main__':
    main()


