#!/usr/bin/env python3
import os, sys, time, json, math

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(PROJECT_ROOT, 'experiments', 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import experiments.mock.rospy as rospy
from experiments.mock.std_msgs.msg import String, Int16
from collections import deque

class ColorTracker:
    """
    Subscribes to '/depth_camera/detections' messages (JSON string).
    Implements a simple PID-like follow controller and publishes navigation commands
    to '/navigation/cmd' as JSON strings: {'linear_mm_s':..., 'angular_deg_s':...}
    """
    def __init__(self):
        rospy.init_node('color_tracker_node')
        rospy.Subscriber('/depth_camera/detections', String, self.detections_cb)
        rospy.Subscriber('/depth', Int16, self.depth_cb)
        self.pub_cmd = rospy.Publisher('/navigation/cmd', String, queue_size=1)
        rospy.loginfo("ColorTracker node started")
        # 控制参数
        self.window = int(rospy.get_param('~filter_window', 5))
        self.target_color = rospy.get_param('~target_color', 'red')
        self.desired_distance_mm = int(rospy.get_param('~desired_distance_mm', 1200))
        self.max_linear = int(rospy.get_param('~max_linear_mm_s', 400))
        self.max_angular = float(rospy.get_param('~max_angular_deg_s', 90.0))
        # 用于稳定检测的简单历史记录
        self.history = deque(maxlen=self.window)
        self.last_depth = None
        # 控制增益
        self.kp_depth = float(rospy.get_param('~kp_depth', 0.5))
        self.kp_angular = float(rospy.get_param('~kp_angular', 0.5))

    def depth_cb(self, msg):
        try:
            self.last_depth = int(msg.data)
        except Exception:
            self.last_depth = None

    def detections_cb(self, msg):
        try:
            payload = json.loads(msg.data)
        except Exception:
            return
        detections = payload.get('detections', [])
        # 选择与目标颜色匹配且面积最大的检测
        candidates = [d for d in detections if d.get('color') == self.target_color]
        if not candidates:
            # 没有看到目标：缓慢停止
            cmd = {'linear_mm_s': 0, 'angular_deg_s': 0}
            self.pub_cmd.publish(String(json.dumps(cmd)))
            return
        # 选择最大面积
        best = max(candidates, key=lambda d: d.get('area', 0))
        centroid = best.get('centroid', [0,0])
        depth_mm = best.get('depth_mm', None) or self.last_depth
        # 根据质心x偏移计算角度命令（假设payload中未提供图像宽度 -> 中心在320）
        img_w = int(rospy.get_param('~image_width', 640))
        cx = centroid[0]
        dx = (float(cx) - img_w/2.0) / (img_w/2.0)  # 归一化 -1..1
        angular = -self.kp_angular * dx * self.max_angular
        # 根据深度误差计算线性速度
        if depth_mm is None:
            depth_mm = self.desired_distance_mm
        depth_error = float(depth_mm) - float(self.desired_distance_mm)
        linear = -self.kp_depth * depth_error
        # 限制范围
        linear = max(-self.max_linear, min(self.max_linear, linear))
        angular = max(-self.max_angular, min(self.max_angular, angular))
        cmd = {'linear_mm_s': int(linear), 'angular_deg_s': float(angular)}
        self.pub_cmd.publish(String(json.dumps(cmd)))
        rospy.loginfo("Published nav cmd: linear=%d mm/s angular=%.2f deg/s (depth=%s)", int(linear), float(angular), str(depth_mm))

def main():
    node = ColorTracker()
    rospy.spin()

if __name__ == '__main__':
    main()


