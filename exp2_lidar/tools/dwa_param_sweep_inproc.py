#!/usr/bin/env python3
"""
进程内 DWA 参数扫描。导入 DWAPlanner 类并在进程内运行，
捕获发布到模拟总线的 /cmd_vel 消息以计算平均 linear.x。
"""
import os, time, json
from importlib import util

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TOOLS_OUT = os.path.join(PROJECT_ROOT, 'tools', 'dwa_sweep_inproc_results.csv')

def run_gamma(g):
    # 为模块初始化设置环境变量
    os.environ['DWA_GAMMA'] = str(g)
    # 重新导入模块
    spec = util.spec_from_file_location('dwamod', os.path.join(PROJECT_ROOT, 'nodes', 'dwa_local_planner.py'))
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # 订阅 cmd_vel 并收集模拟的 rospy 总线发布的样本
    from experiments.mock import rospy
    from experiments.mock.geometry_msgs.msg import Twist
    samples = []
    def cb(msg):
        try:
            samples.append((msg.linear.x, msg.angular.z))
        except Exception:
            pass
    rospy.Subscriber('/cmd_vel', Twist, cb)
    # 实例化规划器
    planner = mod.DWAPlanner()
    # 等待一段时间
    start = time.time()
    while time.time() - start < 4.0:
        time.sleep(0.1)
    # 通过设置其内部停止事件来停止规划器（如果存在）
    try:
        planner._stop.set()
    except Exception:
        pass
    avg = sum([s[0] for s in samples]) / len(samples) if samples else 0.0
    return avg, len(samples)

def main():
    gammas = [0.1, 0.3, 0.5, 1.0]
    rows = []
    for g in gammas:
        print('Running gamma', g)
        avg, n = run_gamma(g)
        print(' -> avg lin', avg, 'n', n)
        rows.append({'gamma': g, 'avg_lin': avg, 'samples': n})
    # 写入 CSV
    import csv
    with open(TOOLS_OUT, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['gamma','avg_lin','samples'])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print('Wrote', TOOLS_OUT)

if __name__ == '__main__':
    main()


