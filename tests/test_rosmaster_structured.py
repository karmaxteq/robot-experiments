import os, sys, time

def test_rosmaster_structured_messages():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    os.environ['MOCK_AUTO_REPORT'] = '1'
    os.environ['MOCK_AUTO_REPORT_FREQ'] = '20.0'
    from experiments.mock import rospy
    from experiments.mock.ros_msgs import MotionMsg, ImuMsg, EncoderMsg
    received = {'motion': [], 'imu': [], 'enc': []}

    rospy.Subscriber('/rosmaster/motion_struct', MotionMsg, lambda m: received['motion'].append(m))
    rospy.Subscriber('/rosmaster/imu_struct', ImuMsg, lambda m: received['imu'].append(m))
    rospy.Subscriber('/rosmaster/encoder_struct', EncoderMsg, lambda m: received['enc'].append(m))

    from experiments.mock import Rosmaster_Lib
    r = Rosmaster_Lib.Rosmaster()
    try:
        t0 = time.time()
        while time.time() - t0 < 3.0 and (len(received['motion'])==0 or len(received['imu'])==0 or len(received['enc'])==0):
            time.sleep(0.02)
        assert len(received['motion']) >= 1
        assert len(received['imu']) >= 1
        assert len(received['enc']) >= 1
    finally:
        r.stop()


