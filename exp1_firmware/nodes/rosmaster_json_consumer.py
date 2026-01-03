#!/usr/bin/env python3
import os
import sys
import time
import json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.std_msgs.msg import String as MockString
from experiments.mock.ros_msgs import MotionMsg, ImuMsg, EncoderMsg

class RosmasterJSONConsumer:
    def __init__(self):
        rospy.init_node('rosmaster_json_consumer')
        rospy.Subscriber('/rosmaster/motion_json', MockString, self.motion_cb)
        rospy.Subscriber('/rosmaster/imu', MockString, self.imu_cb)
        rospy.Subscriber('/rosmaster/encoder', MockString, self.enc_cb)
        self.last_motion = None
        self.last_imu = None
        self.last_enc = None
        rospy.loginfo("Rosmaster JSON 消费者已启动")

    def motion_cb(self, msg):
        # 接受结构化的 MotionMsg 或 JSON 字符串
        if isinstance(msg, MotionMsg):
            self.last_motion = msg.to_dict()
        else:
            try:
                self.last_motion = json.loads(str(msg))
            except Exception:
                self.last_motion = {"raw": str(msg)}
        rospy.loginfo("解析的 motion_json：%s", self.last_motion)

    def imu_cb(self, msg):
        if isinstance(msg, ImuMsg):
            self.last_imu = msg.to_dict()
        else:
            try:
                self.last_imu = json.loads(str(msg))
            except Exception:
                self.last_imu = {"raw": str(msg)}
        rospy.loginfo("解析的 imu：%s", self.last_imu)

    def enc_cb(self, msg):
        if isinstance(msg, EncoderMsg):
            self.last_enc = msg.to_dict()
        else:
            try:
                self.last_enc = json.loads(str(msg))
            except Exception:
                self.last_enc = {"raw": str(msg)}
        rospy.loginfo("解析的编码器：%s", self.last_enc)

def main():
    consumer = RosmasterJSONConsumer()
    # 保持运行以接收报告
    try:
        rospy.spin()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


