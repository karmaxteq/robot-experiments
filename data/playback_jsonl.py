#!/usr/bin/env python3
import os, sys, time, argparse
import json

def playback_jsonl(path, topic, delay=0.1):
    try:
        import sys
        import os
        # 如果还没有，将项目根目录添加到路径中
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(script_dir, '..', '..'))
        mock_path = os.path.join(project_root, 'experiments', 'mock')
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        if mock_path not in sys.path:
            sys.path.insert(0, mock_path)

        from experiments.mock import rospy
        from experiments.mock.std_msgs.msg import String, Int16
    except Exception as e:
        print(f"导入模拟模块失败: {e}")
        print("请使用 PYTHONPATH=experiments/mock 运行以加载模拟rospy")
        return 1
    with open(path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception as e:
                print(f"由于JSON错误跳过第{line_num}行: {e}")
                continue
            # 根据可用的键进行分发
            if 'ranges' in obj:
                # 作为类似LaserScan的字典发布
                try:
                    from experiments.mock.sensor_msgs.msg import LaserScan
                    ls = LaserScan(ranges=obj['ranges'], angle_min=0.0, angle_max=6.283185307179586, angle_increment=6.283185307179586/len(obj['ranges']))
                    rospy.bus.publish(topic or '/scan', ls)
                except Exception:
                    pass
            elif 'mean_depth' in obj or 'depth' in obj:
                # 发布单个深度Int16
                try:
                    from experiments.mock.std_msgs.msg import Int16
                    val = obj.get('mean_depth') or obj.get('depth') or 0
                    rospy.bus.publish(topic or '/depth', Int16(int(val) if val is not None else 0))
                except Exception:
                    pass
            else:
                try:
                    from experiments.mock.std_msgs.msg import String
                    rospy.bus.publish(topic or '/generic', String(json.dumps(obj)))
                except Exception:
                    pass
            time.sleep(delay)
    return 0

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', required=True)
    p.add_argument('--topic', default='')
    p.add_argument('--delay', type=float, default=0.1)
    args = p.parse_args()
    return playback_jsonl(args.input, args.topic, args.delay)

if __name__ == '__main__':
    sys.exit(main())


