#!/usr/bin/env python3
import os
import sys
import time
import math

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
import json

class LocalPlanner:
    def __init__(self):
        rospy.init_node('local_planner')
        rospy.Subscriber('/scan', LaserScan, self.scan_cb)
        rospy.Subscriber('/goal', String, self.goal_cb)
        rospy.Subscriber('/global_plan', String, self.global_plan_cb)
        self.pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
        self.ranges = []
        self.angle_min = 0.0
        self.angle_increment = 0.0
        self.goal = None  # (x,y) in robot frame
        self.safe_dist = 0.5
        self.max_linear = 0.25
        self.k_ang = 1.2
        self.global_plan = []
        self.plan_index = 0
        rospy.loginfo("Local planner started")
        # 启动周期性循环以计算和发布命令，即使扫描异步到达
        import threading
        self._stop_event = threading.Event()
        self._loop_thread = threading.Thread(target=self._loop, daemon=True)
        self._loop_thread.start()

    def _loop(self):
        while not self._stop_event.is_set():
            try:
                self._compute_command()
            except Exception:
                pass
            time.sleep(0.1)

    def goal_cb(self, msg):
        try:
            parts = msg.data.split(',')
            x = float(parts[0]); y = float(parts[1])
            self.goal = (x, y)
            rospy.loginfo("Received goal: %.2f, %.2f", x, y)
        except Exception:
            self.goal = None

    def scan_cb(self, scan):
        self.ranges = list(scan.ranges)
        self.angle_min = scan.angle_min
        self.angle_increment = scan.angle_increment
        self._compute_command()

    def global_plan_cb(self, msg):
        try:
            pts = json.loads(msg.data)
            if isinstance(pts, list):
                self.global_plan = [(float(p.get('x', 0.0)), float(p.get('y', 0.0))) for p in pts]
                self.plan_index = 0
                rospy.loginfo("Global plan received: %d waypoints", len(self.global_plan))
        except Exception:
            rospy.logwarn("Failed to parse global plan")

    def _compute_command(self):
        cmd = Twist()
        # 如果可用则跟随全局规划
        if self.global_plan and self.plan_index < len(self.global_plan):
            wx, wy = self.global_plan[self.plan_index]
            dist = math.hypot(wx, wy)
            ang = math.atan2(wy, wx)
            if dist < 0.25:
                self.plan_index += 1
            else:
                cmd.linear.x = max(0.0, min(self.max_linear, 0.6 * dist))
                cmd.angular.z = self.k_ang * ang
                rospy.loginfo("LocalPlanner following global wp idx=%d dist=%.2f ang=%.2f", self.plan_index, dist, ang)
                self.pub.publish(cmd)
                return
        if not self.ranges or self.goal is None:
            # 没什么可做的
            self.pub.publish(cmd)
            return
        # 计算到目标的期望航向
        gx, gy = self.goal
        desired_theta = math.atan2(gy, gx)
        # 在前方 +-30 度中找到最小范围
        n = len(self.ranges)
        if n == 0:
            self.pub.publish(cmd); return
        mid_idx = n // 2
        window = max(1, int(n * 30 // 360))
        front_window = self.ranges[mid_idx - window: mid_idx + window + 1]
        min_front = min([r for r in front_window if r > 0] + [float('inf')])
        if min_front < self.safe_dist:
            # 障碍物接近：找到最佳间隙（最小范围最大的扇区）
            best_idx = None
            best_val = -1
            sector_size = max(3, int(n * 10 // 360))
            for i in range(0, n, sector_size):
                sector = self.ranges[i:i+sector_size]
                vals = [r for r in sector if r>0]
                if not vals:
                    continue
                v = min(vals)
                if v > best_val:
                    best_val = v
                    best_idx = i + sector_size//2
            if best_idx is None:
                # 后备方案旋转
                cmd.angular.z = 0.8
            else:
                # 计算该扇区相对于机器人的航向
                angle = self.angle_min + best_idx * self.angle_increment
                cmd.angular.z = self.k_ang * angle
        else:
            # 路径清晰：朝向期望航向移动
            ang_err = desired_theta
            cmd.angular.z = self.k_ang * ang_err
            # 线速度按角度误差幅度减少
            cmd.linear.x = max(0.0, self.max_linear * (1.0 - min(abs(ang_err)/math.pi, 1.0)))
        rospy.loginfo("LocalPlanner publishing cmd linear=%.3f ang=%.3f", getattr(cmd.linear,'x',0.0), getattr(cmd.angular,'z',0.0))
        self.pub.publish(cmd)

def main():
    LocalPlanner()
    rospy.spin()

if __name__ == '__main__':
    main()


