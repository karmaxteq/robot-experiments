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
    import RPi.GPIO as GPIO
    HAS_GPIO = True
except Exception:
    HAS_GPIO = False

DIR_PIN_A = 5
DIR_PIN_B = 6
PWM_PIN = 12

def set_motor_speed(speed):
    if HAS_GPIO:
        if speed >= 0:
            GPIO.output(DIR_PIN_A, GPIO.HIGH)
            GPIO.output(DIR_PIN_B, GPIO.LOW)
        else:
            GPIO.output(DIR_PIN_A, GPIO.LOW)
            GPIO.output(DIR_PIN_B, GPIO.HIGH)
        pwm_val = int(min(255, abs(speed)))
        pwm.ChangeDutyCycle(pwm_val * 100.0 / 255.0)
    else:
        dir_str = "FWD" if speed >= 0 else "REV"
        rospy.loginfo("电机设置：%s pwm=%d", dir_str, int(min(255, abs(speed))))

def callback(msg):
    set_motor_speed(msg.data)

def main():
    rospy.init_node('rosmaster_motor_ctrl')
    rospy.Subscriber('/motor_cmd', Int16, callback)
    if HAS_GPIO:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(DIR_PIN_A, GPIO.OUT)
        GPIO.setup(DIR_PIN_B, GPIO.OUT)
        global pwm
        pwm = GPIO.PWM(PWM_PIN, 1000)
        pwm.start(0)
    rospy.loginfo("电机控制节点已启动")
    rospy.spin()

if __name__ == '__main__':
    main()


