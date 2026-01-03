import os, time

def test_auto_report_publishes(monkeypatch):
    # 在导入mock之前通过环境变量启用自动报告
    os.environ['MOCK_AUTO_REPORT'] = '1'
    os.environ['MOCK_AUTO_REPORT_FREQ'] = '1.0'  # 每1秒报告一次
    # 确保项目根目录可导入
    import sys
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    import experiments.mock as mockpkg
    from experiments.mock import Rosmaster_Lib
    from experiments.mock import rospy
    from experiments.mock.std_msgs.msg import String

    received = []
    def cb(msg):
        received.append(msg.data)

    rospy.Subscriber('/rosmaster/auto_report', String, cb)
    r = Rosmaster_Lib.Rosmaster()
    try:
        # 等待最多1秒以获取报告
        t0 = time.time()
        while time.time() - t0 < 1.0 and len(received) == 0:
            time.sleep(0.05)
        assert len(received) >= 1, "No auto report received"
    finally:
        r.stop()


