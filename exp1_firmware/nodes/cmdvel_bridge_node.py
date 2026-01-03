#!/usr/bin/env python3
import sys
import os
# 确保模拟路径可用
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(script_dir, '..', '..', '..'))
mock_path = os.path.join(project_root, 'experiments', 'mock')
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if mock_path not in sys.path:
    sys.path.insert(0, mock_path)

import experiments.mock.rospy as rospy
from experiments.mock.geometry_msgs.msg import Twist
from experiments.mock.std_msgs.msg import Int16

WHEEL_BASE = 0.18
MAX_PWM = 255

def linear_to_pwm(v):
    max_speed = rospy.get_param('~max_speed', 1.0)
    pwm = int(max(-MAX_PWM, min(MAX_PWM, (v / max_speed) * MAX_PWM)))
    return pwm

def cmd_callback(msg):
    v = msg.linear.x
    w = msg.angular.z
    v_l = v - w * WHEEL_BASE / 2.0
    v_r = v + w * WHEEL_BASE / 2.0
    pwm_l = linear_to_pwm(v_l)
    pwm_r = linear_to_pwm(v_r)
    pub_left.publish(Int16(pwm_l))
    pub_right.publish(Int16(pwm_r))

def main():
    global pub_left, pub_right
    rospy.init_node('rosmaster_cmdvel_bridge')
    pub_left = rospy.Publisher('/left_wheel_speed', Int16, queue_size=1)
    pub_right = rospy.Publisher('/right_wheel_speed', Int16, queue_size=1)
    rospy.Subscriber('/cmd_vel', Twist, cmd_callback)
    rospy.loginfo("cmd_vel bridge started")
    rospy.spin()

if __name__ == '__main__':
    main()


