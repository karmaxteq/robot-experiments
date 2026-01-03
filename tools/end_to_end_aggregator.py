#!/usr/bin/env python3
import os
import sys
import time
import json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
COMMON_MOCK = os.path.abspath(os.path.join(PROJECT_ROOT, 'experiments', 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.std_msgs.msg import String
from experiments.mock.ros_msgs import MotionMsg, ImuMsg, EncoderMsg
try:
    from experiments.mock.geometry_msgs.msg import Twist
except Exception:
    Twist = None

class Aggregator:
    def __init__(self, topics=None, out_file=None):
        rospy.init_node('end_to_end_aggregator')
        self.topics = topics or ['/rosmaster/motion_struct','/rosmaster/imu_struct','/rosmaster/encoder_struct','/color_tracking/pos','/cmd_vel','/depth_camera/color_detect','/depth','/rosmaster/motion_json','/rosmaster/motion']
        self.events = []
        self._stopped = False
        self.out_file = out_file or os.path.join(PROJECT_ROOT, 'experiments', 'artifacts', f'end_to_end_report_{int(time.time())}.json')
        os.makedirs(os.path.dirname(self.out_file), exist_ok=True)
        self._register_subs()

    def _record(self, topic, msg):
        # 将消息标准化为结构化负载
        try:
            if isinstance(msg, MotionMsg):
                msg_type = 'MotionMsg'
                payload = msg.to_dict()
            elif isinstance(msg, ImuMsg):
                msg_type = 'ImuMsg'
                payload = msg.to_dict()
            elif isinstance(msg, EncoderMsg):
                msg_type = 'EncoderMsg'
                payload = msg.to_dict()
            else:
                # 尝试提取 .data 或转换为字符串
                raw = getattr(msg, 'data', msg)
                try:
                    # 如果是 JSON 字符串，则解析
                    import json as _json
                    payload = _json.loads(raw) if isinstance(raw, str) and raw.strip().startswith('{') else str(raw)
                except Exception:
                    payload = str(raw)
                msg_type = type(msg).__name__
        except Exception:
            msg_type = type(msg).__name__
            payload = str(msg)
        ev = {
            't': time.time(),
            'topic': topic,
            'msg_type': msg_type,
            'payload': payload
        }
        self.events.append(ev)

    def _register_subs(self):
        for t in self.topics:
            # 通用订阅者：回调捕获主题
            def make_cb(topic):
                return lambda msg: self._record(topic, msg)
            rospy.Subscriber(t, object, make_cb(t))

    def stop_and_write(self):
        self._stopped = True
        # 将事件写入文件
        with open(self.out_file, 'w') as f:
            json.dump({'generated_at': time.time(), 'events': self.events}, f, indent=2)
        return self.out_file

def main_demo(duration=2.0):
    ag = Aggregator()
    time.sleep(duration)
    path = ag.stop_and_write()
    print("Wrote end-to-end report:", path)
    return path

if __name__ == '__main__':
    main_demo()


