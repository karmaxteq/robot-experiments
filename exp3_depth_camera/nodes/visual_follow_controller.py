#!/usr/bin/env python3
import os, sys, time, json, math
HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.std_msgs.msg import String

class VisualFollowController:
    """
    Subscribes to '/object_tracker/tracks' JSON and follows a target ID or color.
    Publishes '/navigation/cmd' JSON with linear_mm_s and angular_deg_s.
    """
    def __init__(self):
        rospy.init_node('visual_follow_controller')
        rospy.Subscriber('/object_tracker/tracks', String, self.tracks_cb)
        self.pub = rospy.Publisher('/navigation/cmd', String, queue_size=1)
        self.target_id = int(rospy.get_param('~target_id', -1))
        self.target_color = rospy.get_param('~target_color', None)
        self.image_width = int(rospy.get_param('~image_width', 640))
        self.desired_distance_mm = int(rospy.get_param('~desired_distance_mm', 1200))
        self.max_linear = int(rospy.get_param('~max_linear_mm_s', 400))
        self.max_angular = float(rospy.get_param('~max_angular_deg_s', 90.0))
        # 深度PID增益
        self.kp_depth = float(rospy.get_param('~kp_depth', 0.5))
        self.ki_depth = float(rospy.get_param('~ki_depth', 0.0))
        self.kd_depth = float(rospy.get_param('~kd_depth', 0.0))
        # 角度PID增益
        self.kp_angular = float(rospy.get_param('~kp_angular', 0.8))
        self.ki_angular = float(rospy.get_param('~ki_angular', 0.0))
        self.kd_angular = float(rospy.get_param('~kd_angular', 0.0))
        # PID的积分器和上一次误差
        self.int_depth = 0.0
        self.last_depth_err = None
        self.int_angular = 0.0
        self.last_angular_err = None
        self.last_time = time.time()
        # 状态机参数
        self.state = rospy.get_param('~start_state', 'SEARCH')  # SEARCH, FOLLOW, APPROACH, STOP
        self.approach_distance_mm = int(rospy.get_param('~approach_distance_mm', 600))
        self.stop_distance_mm = int(rospy.get_param('~stop_distance_mm', 300))
        self.search_angular_speed = float(rospy.get_param('~search_angular_deg_s', 30.0))
        rospy.loginfo("VisualFollowController started target_id=%s target_color=%s state=%s", str(self.target_id), str(self.target_color), str(self.state))

    def reset_controller(self):
        self.int_depth = 0.0
        self.last_depth_err = None
        self.int_angular = 0.0
        self.last_angular_err = None
        self.last_time = time.time()

    def tracks_cb(self, msg):
        now = time.time()
        try:
            payload = json.loads(msg.data)
        except Exception:
            return
        tracks = payload.get('tracks', [])
        # 选择目标
        chosen = None
        if self.target_id >= 0:
            for t in tracks:
                if t.get('id') == self.target_id:
                    chosen = t
                    break
        if chosen is None and self.target_color:
            # 跟踪可能不包含颜色；如果不，则此处不按颜色选择
            for t in tracks:
                if t.get('color') == self.target_color or t.get('label') == self.target_color:
                    chosen = t
                    break
        if chosen is None:
            # 选择最近的（最小深度）跟踪
            depth_candidates = [t for t in tracks if t.get('depth_mm') is not None]
            if depth_candidates:
                chosen = min(depth_candidates, key=lambda x: x.get('depth_mm', 1e9))
        if chosen is None and tracks:
            # 回退：选择最大命中数
            chosen = max(tracks, key=lambda x: x.get('hits', 0))
        if chosen is None:
            # 没有目标：进入SEARCH状态并缓慢旋转
            self.state = 'SEARCH'
            self.reset_controller()
            cmd = {'linear_mm_s': 0, 'angular_deg_s': float(self.search_angular_speed)}
            self.pub.publish(String(json.dumps(cmd)))
            return

        # 使用PID和状态机计算控制
        centroid = chosen.get('centroid', [self.image_width//2, 0])
        depth_mm = chosen.get('depth_mm', None)
        cx = float(centroid[0])
        # 归一化角度误差 (-1..1)
        ang_err = (cx - float(self.image_width)/2.0) / (float(self.image_width)/2.0)
        if depth_mm is None:
            depth_mm = self.desired_distance_mm
        depth_err = float(depth_mm) - float(self.desired_distance_mm)

        # 时间增量
        now_t = time.time()
        dt = max(1e-3, now_t - self.last_time)
        self.last_time = now_t

        # 角度PID
        if self.last_angular_err is None:
            self.last_angular_err = ang_err
        self.int_angular += ang_err * dt
        deriv_ang = (ang_err - self.last_angular_err) / dt
        ang_output = -(self.kp_angular * ang_err + self.ki_angular * self.int_angular + self.kd_angular * deriv_ang) * self.max_angular
        self.last_angular_err = ang_err

        # 深度PID
        if self.last_depth_err is None:
            self.last_depth_err = depth_err
        self.int_depth += depth_err * dt
        deriv_dep = (depth_err - self.last_depth_err) / dt
        lin_output = -(self.kp_depth * depth_err + self.ki_depth * self.int_depth + self.kd_depth * deriv_dep)
        self.last_depth_err = depth_err

        # 限制范围
        lin_output = max(-self.max_linear, min(self.max_linear, lin_output))
        ang_output = max(-self.max_angular, min(self.max_angular, ang_output))

        # 状态转换
        if self.state == 'SEARCH':
            self.state = 'FOLLOW'
        if self.state == 'FOLLOW':
            if depth_mm <= self.approach_distance_mm:
                self.state = 'APPROACH'
        if self.state == 'APPROACH':
            if depth_mm <= self.stop_distance_mm:
                self.state = 'STOP'
        if self.state == 'STOP':
            lin_output = 0
            ang_output = 0

        cmd = {'linear_mm_s': int(lin_output), 'angular_deg_s': float(ang_output)}
        self.pub.publish(String(json.dumps(cmd)))
        rospy.loginfo("VisualFollow state=%s linear=%d angular=%.2f id=%s depth=%s cx=%.1f", self.state, int(lin_output), float(ang_output), str(chosen.get('id')), str(depth_mm), cx)

def main():
    ctrl = VisualFollowController()
    rospy.spin()

if __name__ == '__main__':
    main()


