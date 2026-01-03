#!/usr/bin/env python3
import os, sys, time, json, math

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

try:
    import rospy
    from geometry_msgs.msg import Twist
    from std_msgs.msg import String
    _HAS_ROS = True
except Exception:
    # 回退到模拟rospy
    import experiments.mock.rospy as rospy  # type: ignore
    from experiments.mock.std_msgs.msg import String  # type: ignore

    class Twist:
        def __init__(self):
            class _Linear:
                x = 0.0
            class _Angular:
                z = 0.0
            self.linear = _Linear()
            self.angular = _Angular()
    _HAS_ROS = False

def cmd_cb(msg, pub):
    try:
        payload = json.loads(msg.data)
    except Exception:
        return
    lin_mm_s = float(payload.get('linear_mm_s', 0.0))
    ang_deg_s = float(payload.get('angular_deg_s', 0.0))
    twist = Twist()
    # 转换 mm/s -> m/s
    twist.linear.x = lin_mm_s / 1000.0
    # 转换 deg/s -> rad/s
    twist.angular.z = math.radians(ang_deg_s)
    try:
        pub.publish(twist)
    except Exception:
        # 如果是模拟发布器，发布仍会记录对象
        pub.publish(twist)

def main():
    rospy.init_node('ros_wrapper_cmd')
    pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
    # 订阅JSON命令话题
    def _cb(msg):
        cmd_cb(msg, pub)
    rospy.Subscriber('/navigation/cmd', String, _cb)
    rospy.loginfo("ros_wrapper_cmd started (ROS present=%s). Converting /navigation/cmd -> /cmd_vel", str(_HAS_ROS))
    rospy.spin()

if __name__ == '__main__':
    main()


