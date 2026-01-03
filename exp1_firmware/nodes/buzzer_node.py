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
from experiments.mock.std_msgs.msg import String
import time
try:
    import RPi.GPIO as GPIO
    HAS_GPIO = True
except Exception:
    HAS_GPIO = False

BUZZER_PIN = 12  # 根据你的主板调整 (BCM)

def play_buzzer_once(duration=0.2):
    if HAS_GPIO:
        GPIO.output(BUZZER_PIN, GPIO.HIGH)
        time.sleep(duration)
        GPIO.output(BUZZER_PIN, GPIO.LOW)
    else:
        rospy.loginfo("模拟蜂鸣器鸣叫 ({}秒)".format(duration))

def callback(msg):
    text = msg.data
    if text.startswith("beep"):
        parts = text.split(":")
        dur = float(parts[1]) if len(parts) > 1 else 0.2
        play_buzzer_once(dur)
    elif text.startswith("pattern:"):
        pats = text.split(":", 1)[1].split(",")
        for p in pats:
            if p == "short":
                play_buzzer_once(0.12)
            elif p == "long":
                play_buzzer_once(0.4)
            time.sleep(0.08)
    else:
        rospy.loginfo("未知蜂鸣器命令：%s", text)

def main():
    rospy.init_node('rosmaster_buzzer')
    rospy.Subscriber('/buzzer_cmd', String, callback)
    if HAS_GPIO:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(BUZZER_PIN, GPIO.OUT)
        GPIO.output(BUZZER_PIN, GPIO.LOW)
    rospy.loginfo("蜂鸣器节点已启动")
    rospy.spin()

if __name__ == '__main__':
    main()


