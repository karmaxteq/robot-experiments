#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

NODE_PATH = os.path.join(HERE, 'nodes', 'local_planner_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('local_planner_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['local_planner_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_scans_and_goal():
    time.sleep(0.2)
    # 发布一个前方的目标
    from experiments.mock.std_msgs.msg import String as MockString, Int16 as MockInt16
    import experiments.mock.rospy as mock_rospy
    mock_rospy.bus.publish('/goal', MockString('2.0,0.0'))
    # 在一些帧中模拟前方的障碍物
    for i in range(10):
        ranges = [5.0]*360
        if i < 4:
            for a in range(170,191):
                ranges[a%360] = 0.3
        # 构建一个简单的模拟 LaserScan
        try:
            from experiments.mock.sensor_msgs.msg import LaserScan as LS
            ls = LS(ranges=ranges, angle_min=0.0, angle_max=6.283185307179586, angle_increment=6.283185307179586/360)
            mock_rospy.bus.publish('/scan', ls)
        except Exception as e:
            print(f"Error publishing scan: {e}")
        time.sleep(0.15)

def main():
    load_and_start(NODE_PATH)
    # 同时启动 costmap 节点来提供 costmap 快照
    try:
        import importlib.util, sys
        cost_path = os.path.join(HERE, 'nodes', 'costmap_node.py')
        spec = importlib.util.spec_from_file_location('costmap_node', cost_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules['costmap_node'] = mod
        spec.loader.exec_module(mod)
        t_cost = threading.Thread(target=mod.main, daemon=True)
        t_cost.start()
    except Exception:
        pass
    pub_thread = threading.Thread(target=publish_scans_and_goal, daemon=True)
    pub_thread.start()
    try:
        time.sleep(2.0)
    except KeyboardInterrupt:
        pass
    from experiments.mock import Rosmaster_Lib
    # 无操作

if __name__ == '__main__':
    main()


