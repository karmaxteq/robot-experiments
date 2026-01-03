#!/usr/bin/env python3
import os, sys, time, json, csv
HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
OUT_DIR = os.path.join(PROJECT_ROOT, 'experiments', 'artifacts', f'exp2_record_{int(time.time())}')
os.makedirs(OUT_DIR, exist_ok=True)

def main(duration=8.0):
    if PROJECT_ROOT not in sys.path:
        sys.path.insert(0, PROJECT_ROOT)
    from experiments.mock import rospy
    from experiments.mock.geometry_msgs.msg import Twist
    from experiments.mock.std_msgs.msg import String

    csv_path = os.path.join(OUT_DIR, 'timeseries.csv')
    f = open(csv_path, 'w', newline='')
    writer = csv.writer(f)
    writer.writerow(['t','topic','payload'])

    def write(topic, payload):
        writer.writerow([time.time(), topic, json.dumps(payload)])
        f.flush()

    def cb_global(msg):
        try:
            lst = json.loads(msg.data)
        except Exception:
            lst = msg.data
        write('/global_plan', lst)

    def cb_amcl(msg):
        try:
            d = json.loads(msg.data)
        except Exception:
            d = msg.data
        write('/amcl_pose', d)

    def cb_cmd(msg):
        write('/cmd_vel', {'vx': getattr(msg.linear,'x',0.0), 'w': getattr(msg.angular,'z',0.0)})

    rospy.Subscriber('/global_plan', String, cb_global)
    rospy.Subscriber('/amcl_pose', String, cb_amcl)
    rospy.Subscriber('/cmd_vel', Twist, cb_cmd)

    # 运行指定时长
    start = time.time()
    while time.time() - start < duration:
        time.sleep(0.1)

    f.close()
    print('Wrote timeseries to', csv_path)
    return csv_path

if __name__ == '__main__':
    main()


