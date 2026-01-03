#!/usr/bin/env python3
"""
exp1_firmware 模拟环境的自动化单元测试运行器。
在线程中启动节点，发布测试消息，并断言预期行为。
成功时退出代码为 0，失败时为非零。
"""
import os
import sys
import time
import threading
import importlib.util

HERE = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')
NODES_PATH = os.path.join(HERE, 'nodes')

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import experiments.mock.rospy as rospy  # mock
from experiments.mock.std_msgs.msg import Int16, String
from experiments.mock.geometry_msgs.msg import Twist
from experiments.mock import Rosmaster_Lib

MODULES = [
    ('buzzer', os.path.join(NODES_PATH, 'buzzer_node.py')),
    ('servo_pwm', os.path.join(NODES_PATH, 'servo_pwm_node.py')),
    ('motor_ctrl', os.path.join(NODES_PATH, 'motor_ctrl_node.py')),
    ('cmdvel_bridge', os.path.join(NODES_PATH, 'cmdvel_bridge_node.py')),
    ('serial_servo', os.path.join(NODES_PATH, 'serial_servo_node.py')),
]

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def start_node_in_thread(mod):
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return t

def publish(topic, msg):
    rospy.bus.publish(topic, msg)

def contains_log(substr):
    return any(substr in text for _, text in rospy._logs)

def run():
    try:
        # 启动节点
        mods = {}
        threads = []
        for name, path in MODULES:
            mod = load_module(name, path)
            mods[name] = mod
            threads.append(start_node_in_thread(mod))
            time.sleep(0.05)

        time.sleep(0.3)

        # 发布消息
        publish('/buzzer_cmd', String("pattern:short,long,short"))
        time.sleep(0.1)
        publish('/servo/angle', Int16(90))
        time.sleep(0.1)
        publish('/motor_cmd', Int16(200))
        time.sleep(0.1)
        tw = Twist()
        tw.linear.x = 0.2
        tw.angular.z = 0.0
        publish('/cmd_vel', tw)
        time.sleep(0.1)
        publish('/serial_servo/angle', Int16(90))
        time.sleep(0.2)

        # 实例化模拟 Rosmaster 并调用 API
        bot = Rosmaster_Lib.Rosmaster(car_type=1, com="/dev/mock", debug=False)
        bot.set_beep(50)
        bot.set_pwm_servo(1, 120)
        bot.set_motor(50, 50, 50, 50)
        bot.set_car_motion(0.5, 0.0, 0.0)

        # 允许处理
        time.sleep(0.5)

        # 断言
        failures = []
        if not contains_log("模拟蜂鸣器鸣叫"):
            failures.append("蜂鸣器未发出模拟鸣叫日志")
        if not contains_log("设置舵机 #0 为 90 度"):
            failures.append("舵机节点未记录预期的设置消息")
        if not contains_log("电机设置：FWD pwm=200"):
            failures.append("电机节点未记录预期的 pwm 消息")
        if not contains_log("设置串口舵机 1 -> 90"):
            failures.append("串口舵机节点未记录预期消息")
        # Rosmaster模拟检查
        vx, vy, vz = bot.get_motion_data()
        if abs(vx - 0.5) > 1e-6:
            failures.append("Rosmaster 模拟运动 vx 意外：{}".format((vx, vy, vz)))
        if bot.get_battery_voltage() != 12.0:
            failures.append("Rosmaster 模拟电池意外：{}".format(bot.get_battery_voltage()))
        if bot.get_uart_servo_angle(1) != 120:
            failures.append("Rosmaster 模拟舵机角度意外：{}".format(bot.get_uart_servo_angle(1)))

        # 关闭模拟
        rospy.shutdown()

        if failures:
            print("TEST FAILED:")
            for f in failures:
                print(" -", f)
            return 2
        else:
            print("ALL TESTS PASSED")
            return 0
    except Exception as e:
        print("TEST RUN ERROR:", e)
        import traceback
        traceback.print_exc()
        return 3

if __name__ == '__main__':
    sys.exit(run())


