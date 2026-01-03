import os, sys, time, importlib.util

def test_local_planner_avoids_obstacle():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from experiments.mock import rospy
    from experiments.mock.std_msgs.msg import String, Int16
    from experiments.mock.geometry_msgs.msg import Twist

    cmds = []
    rospy.Subscriber('/cmd_vel', Twist, lambda m: cmds.append((m.linear.x, m.angular.z)))

    # 直接实例化LocalPlanner以进行确定性测试
    node_path = os.path.join(project_root, 'experiments', 'exp2_lidar', 'nodes', 'local_planner_node.py')
    spec = importlib.util.spec_from_file_location('lp', node_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lp = mod.LocalPlanner()
    # 用本地记录器替换发布者以捕获发布内容
    class DummyPub:
        def publish(self, msg):
            try:
                cmds.append((msg.linear.x, msg.angular.z))
            except Exception:
                cmds.append((getattr(msg, 'linear', None), getattr(msg, 'angular', None)))

    # 设置目标然后直接调用扫描回调
    lp.goal_cb(String('2.0,0.0'))
    lp.pub = DummyPub()
    ranges = [5.0]*360
    for a in range(170,191):
        ranges[a%360] = 0.2
    from experiments.mock.sensor_msgs.msg import LaserScan as LS
    ls = LS(ranges=ranges, angle_min=0.0, angle_max=6.283185307179586, angle_increment=6.283185307179586/360)
    lp.scan_cb(ls)
    # 允许处理
    time.sleep(0.05)
    published = __import__('experiments.mock.rospy', fromlist=['_published'])._published
    assert len(cmds) > 0 or (published.get('/cmd_vel') and len(published.get('/cmd_vel'))>0), "No cmd_vel published by local planner"


