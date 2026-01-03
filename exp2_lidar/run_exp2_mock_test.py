#!/usr/bin/env python3
import os
import sys
import time
import threading
import importlib.util

HERE = os.path.dirname(__file__)
MOCK_PATH = os.path.join(HERE, 'mock')
EXP1_MOCK = os.path.join(os.path.dirname(HERE), 'exp1_firmware', 'mock')
NODES_PATH = os.path.join(HERE, 'nodes')

sys.path.insert(0, MOCK_PATH)
sys.path.insert(0, EXP1_MOCK)

import rospy
from sensor_msgs.msg import LaserScan

MODULES = [
    ('gmapping', os.path.join(NODES_PATH, 'gmapping_demo.py')),
    ('costmap', os.path.join(NODES_PATH, 'costmap_node.py')),
    ('global_planner', os.path.join(NODES_PATH, 'global_planner.py')),
    ('local_planner', os.path.join(NODES_PATH, 'local_planner_node.py')),
    ('dwa', os.path.join(NODES_PATH, 'dwa_local_planner.py')),
    ('obstacle', os.path.join(NODES_PATH, 'obstacle_avoidance_node.py')),
    ('scan_follower', os.path.join(NODES_PATH, 'scan_follower.py')),
]

def load_and_start(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_test_scans():
    time.sleep(0.2)
    # 交替的清晰和障碍物扫描
    for i in range(8):
        if i % 4 == 3:
            ranges = [5.0]*360
            for a in range(175,186):
                ranges[a%360] = 0.3
        else:
            ranges = [5.0]*360
        scan = LaserScan(ranges=ranges, angle_min=0.0, angle_max=6.283185307179586, angle_increment=6.283185307179586/360)
        rospy.bus.publish('/scan', scan)
        time.sleep(0.2)

def run():
    mods = {}
    threads = []
    for name, path in MODULES:
        mod, t = load_and_start(name, path)
        mods[name] = mod
        threads.append(t)
        time.sleep(0.1)

    pub_thread = threading.Thread(target=publish_test_scans, daemon=True)
    pub_thread.start()
    # 允许节点运行并产生产物
    time.sleep(2.0)
    rospy.shutdown()
    # 验证：检查日志中产生的产物
    out_dir = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')
    found_map = False
    found_costmap = False
    found_loop = False
    found_png = False
    found_plan = False
    if os.path.isdir(out_dir):
        for root, dirs, files in os.walk(out_dir):
            for f in files:
                if f.startswith('map_snapshot_') and f.endswith('.npy'):
                    found_map = True
                if f.startswith('costmap') and f.endswith('.npy'):
                    found_costmap = True
                if f == 'loop_events.log':
                    found_loop = True
                if f.endswith('.png'):
                    found_png = True
                if f.startswith('rrt_plan_') and f.endswith('.json'):
                    found_plan = True
    print("Integration test artifacts: map_snapshot_npy=", found_map, " costmap_npy=", found_costmap, " loop_log=", found_loop)
    print("Additional artifacts: pngs=", found_png, " plans=", found_plan)
    # 如果关键产物缺失则返回非零值
    if not (found_map and found_costmap):
        return 2
    return 0

if __name__ == '__main__':
    run()


