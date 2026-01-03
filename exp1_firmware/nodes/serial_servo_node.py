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
import experiments.mock.serial as serial

SERIAL_PORT = rospy.get_param('~serial_port', '/dev/ttyUSB0')
BAUDRATE = rospy.get_param('~baudrate', 57600)

def set_servo_angle(servo_id, angle):
    cmd = "#{}:{}\n".format(servo_id, int(angle)).encode('utf-8')
    ser.write(cmd)

def callback(msg):
    angle = max(0, min(300, msg.data))
    set_servo_angle(1, angle)
    rospy.loginfo("设置串口舵机 1 -> %d", angle)

def main():
    global ser
    rospy.init_node('rosmaster_serial_servo')
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0.5)
    rospy.Subscriber('/serial_servo/angle', Int16, callback)
    rospy.loginfo("串口舵机节点已在 %s 上启动", SERIAL_PORT)
    rospy.spin()
    ser.close()

if __name__ == '__main__':
    main()


