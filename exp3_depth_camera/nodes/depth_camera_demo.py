#!/usr/bin/env python3
import os
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
sys.path.insert(0, COMMON_MOCK)

import rospy
from std_msgs.msg import String
from std_msgs.msg import Int16

def main():
    rospy.init_node('depth_camera_demo')
    rospy.loginfo("Depth camera demo started (mock)")
    # 以简单消息发布几个模拟帧
    for i in range(5):
        rospy.loginfo("Publishing mock depth frame %d", i+1)
        # 发布模拟颜色检测
        rospy.bus.publish('/depth_camera/color_detect', String('red' if i%2==0 else 'green'))
        # 以厘米为单位发布模拟深度
        rospy.bus.publish('/depth', Int16(40 + i*10))
        time.sleep(0.2)
    rospy.loginfo("Depth camera demo finished")

if __name__ == '__main__':
    main()


