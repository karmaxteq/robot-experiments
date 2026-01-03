#!/usr/bin/env python3
import os
import sys
import time
import threading
import importlib.util

HERE = os.path.dirname(__file__)
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
NODES_PATH = os.path.join(HERE, 'nodes')

sys.path.insert(0, COMMON_MOCK)

import rospy  # 这将导入模拟的 rospy
from std_msgs.msg import Int16, String
from geometry_msgs.msg import Twist
import Rosmaster_Lib

MODULES = [
    ('buzzer', os.path.join(NODES_PATH, 'buzzer_node.py')),
    ('servo_pwm', os.path.join(NODES_PATH, 'servo_pwm_node.py')),
    ('motor_ctrl', os.path.join(NODES_PATH, 'motor_ctrl_node.py')),
    ('cmdvel_bridge', os.path.join(NODES_PATH, 'cmdvel_bridge_node.py')),
    ('serial_servo', os.path.join(NODES_PATH, 'serial_servo_node.py')),
]

threads = []
modules = {}

def load_and_start(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print("导入错误", name, e)
        raise
    # 在线程中运行主函数
    t = threading.Thread(target=mod.main, name=name, daemon=True)
    t.start()
    return mod, t

def publish(topic, msg):
    rospy.bus.publish(topic, msg)

def run_tests():
    # 启动所有节点
    for name, path in MODULES:
        mod, t = load_and_start(name, path)
        modules[name] = mod
        threads.append(t)
        time.sleep(0.1)

    time.sleep(0.5)
    print("正在发布测试消息...")
    publish('/buzzer_cmd', String("pattern:short,long,short"))
    time.sleep(0.2)
    publish('/servo/angle', Int16(90))
    time.sleep(0.2)
    publish('/motor_cmd', Int16(200))
    time.sleep(0.2)
    # cmd_vel: 前进 0.2 m/s
    tw = Twist()
    tw.linear.x = 0.2
    tw.angular.z = 0.0
    publish('/cmd_vel', tw)
    time.sleep(0.2)
    publish('/serial_servo/angle', Int16(90))

    # 实例化模拟 Rosmaster 以测试类似 py_install 的 API
    print("正在实例化模拟 Rosmaster 并调用核心方法...")
    bot = Rosmaster_Lib.Rosmaster(car_type=1, com="/dev/mock", debug=True)
    bot.set_beep(50)
    bot.set_pwm_servo(1, 120)
    bot.set_motor(50, 50, 50, 50)
    bot.set_car_motion(0.5, 0.0, 0.0)
    print("Rosmaster 运动数据：", bot.get_motion_data())
    print("Rosmaster 电池：", bot.get_battery_voltage())
    print("Rosmaster 舵机1 角度：", bot.get_uart_servo_angle(1))
    time.sleep(0.2)

    # 允许节点处理
    time.sleep(1.0)

    # 收集日志
    print("\\n收集的 rospy 日志条目：")
    for level, text in rospy._logs:
        print(level, text)

    # 关闭
    print("\\n正在关闭模拟 rospy...")
    rospy.shutdown()
    time.sleep(0.2)

if __name__ == '__main__':
    run_tests()


