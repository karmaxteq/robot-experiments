import os, time, sys

def test_multi_reports(monkeypatch):
    # 确保项目根目录可导入
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    # 启用自动报告
    os.environ['MOCK_AUTO_REPORT'] = '1'
    os.environ['MOCK_AUTO_REPORT_FREQ'] = '20.0'
    import experiments.mock as mockpkg
    from experiments.mock import rospy
    from experiments.mock.std_msgs.msg import String
    from experiments.mock import Rosmaster_Lib

    received = {'motion': [], 'imu': [], 'encoder': []}
    rospy.Subscriber('/rosmaster/motion', String, lambda m: received['motion'].append(m.data))
    rospy.Subscriber('/rosmaster/imu', String, lambda m: received['imu'].append(m.data))
    rospy.Subscriber('/rosmaster/encoder', String, lambda m: received['encoder'].append(m.data))

    r = Rosmaster_Lib.Rosmaster()
    try:
        # 等待最多1秒
        t0 = time.time()
        while time.time() - t0 < 1.0 and (len(received['motion'])==0 or len(received['imu'])==0 or len(received['encoder'])==0):
            time.sleep(0.02)
        assert len(received['motion']) >= 1
        assert len(received['imu']) >= 1
        assert len(received['encoder']) >= 1
    finally:
        r.stop()


