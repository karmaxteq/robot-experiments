import os, sys, time
import importlib.util

def test_color_tracker_temporal_filter():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from experiments.mock import rospy
    from experiments.mock.std_msgs.msg import String, Int16

    received = []
    rospy.Subscriber('/color_tracking/pos', String, lambda m: received.append(m.data))

    # 加载节点模块并在线程中启动
    node_path = os.path.join(project_root, 'experiments', 'exp3_depth_camera', 'nodes', 'color_tracker_node.py')
    spec = importlib.util.spec_from_file_location('ct_node', node_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # 直接实例化ColorTracker以进行确定性测试
    ct = mod.ColorTracker()
    # 通过直接调用回调发布噪声序列
    seq = ['noise','red','noise','red','red']
    for s in seq:
        ct.depth_cb(Int16(50 if s == 'red' else 80))
        ct.color_cb(String(s))
        time.sleep(0.05)
    # 允许处理
    time.sleep(0.1)
    # 期望last_published为'red'
    assert getattr(ct, 'last_published', None) == 'red'


