#!/usr/bin/env python3
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

from experiments.mock.Rosmaster_Lib import Rosmaster
import rospy

def main():
    rospy.init_node('rgb_demo')
    rospy.loginfo("RGB demo started")
    bot = Rosmaster()
    # 循环几个颜色
    colors = [(0,255,0),(255,0,0),(0,0,255)]
    for idx, (r,g,b) in enumerate(colors):
        rospy.loginfo("设置灯 %d 为 %d,%d,%d", idx, r, g, b)
        bot.set_colorful_lamps(idx, r, g, b)
        time.sleep(0.2)
    # 运行一个效果
    rospy.loginfo("开始 RGB 效果：呼吸")
    bot.set_colorful_effect(3, speed=5)
    time.sleep(1.0)
    rospy.loginfo("停止 RGB 效果")
    bot.set_colorful_effect(0)
    bot.stop()
    rospy.loginfo("RGB 演示完成")

if __name__ == '__main__':
    main()


