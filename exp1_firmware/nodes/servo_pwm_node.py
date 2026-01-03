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
from experiments.mock.std_msgs.msg import Int16
try:
    # 可选：Adafruit PCA9685 库使用
    import board, busio
    from adafruit_pca9685 import PCA9685
    HAS_PCA = True
except Exception:
    HAS_PCA = False

SERVO_CHANNEL = 0
MIN_PULSE = 150
MAX_PULSE = 600

def angle_to_pulse(angle):
    ratio = float(angle) / 180.0
    return int(MIN_PULSE + (MAX_PULSE - MIN_PULSE) * ratio)

def callback(msg):
    angle = max(0, min(180, msg.data))
    pulse = angle_to_pulse(angle)
    if HAS_PCA:
        pca.channels[SERVO_CHANNEL].duty_cycle = int(pulse * 16)
    else:
        rospy.loginfo("设置舵机 #%d 为 %d 度 (脉冲 %d)", SERVO_CHANNEL, angle, pulse)

def main():
    rospy.init_node('rosmaster_servo_pwm')
    rospy.Subscriber('/servo/angle', Int16, callback)
    if HAS_PCA:
        i2c = busio.I2C(board.SCL, board.SDA)
        global pca
        pca = PCA9685(i2c)
        pca.frequency = 50
    rospy.loginfo("舵机 PWM 节点已启动")
    rospy.spin()

if __name__ == '__main__':
    main()


