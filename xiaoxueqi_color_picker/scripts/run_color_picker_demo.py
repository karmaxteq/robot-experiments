#!/usr/bin/env python3
import os, sys, time, threading, importlib.util, random, argparse

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
sys.path.insert(0, COMMON_MOCK)

import rospy
from std_msgs.msg import String

NODE_PATH = os.path.join(HERE, 'nodes', 'color_picker_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('color_picker_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['color_picker_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_color_sequence(seed=0, per_color_pulses=6, noise_prob=0.2, pulse_delay=0.15):
    """
    发布一系列颜色检测结果和相应的深度读数。
    这模拟了有噪声的检测，以便可以测试节点的过滤逻辑。
    """
    random.seed(seed)
    time.sleep(0.2)
    colors = ['red', 'green', 'blue']
    for c in colors:
        base_depth = 50 if c == 'red' else 80
        for i in range(per_color_pulses):
            # 偶尔发布有噪声/不同的颜色
            if random.random() < noise_prob:
                noisy = random.choice([col for col in colors if col != c])
                detect_color = noisy
            else:
                detect_color = c
            # 深度噪声 +/- 5厘米
            depth_val = int(base_depth + random.uniform(-5.0, 5.0))
            rospy.bus.publish('/depth_camera/color_detect', String(detect_color))
            from experiments.mock.std_msgs.msg import Int16 as MockInt16
            rospy.bus.publish('/depth', MockInt16(depth_val))
            time.sleep(pulse_delay)
        # 颜色目标之间的短暂暂停
        time.sleep(0.25)

def summarize_artifacts():
    # 尝试读取artifact文件并打印最后几行
    try:
        from experiments.mock import config as mock_config
        rpt_dir = mock_config.ARTIFACTS_DIR
        rpt_file = os.path.join(rpt_dir, 'color_pick_report.jsonl')
        if os.path.exists(rpt_file):
            with open(rpt_file, 'r') as f:
                lines = [l.strip() for l in f.readlines() if l.strip()]
            print("=== Artifact摘要（最后5条记录）===")
            for ln in lines[-5:]:
                print(ln)
        else:
            print("在", rpt_file, "处未找到artifact文件")
    except Exception as e:
        print("无法读取artifacts:", e)

def main():
    parser = argparse.ArgumentParser(description="运行颜色选择器演示（mock）。")
    parser.add_argument('--seed', type=int, default=0, help='random seed for demo')
    parser.add_argument('--pulses', type=int, default=6, help='detections published per color')
    parser.add_argument('--noise', type=float, default=0.2, help='probability of noisy detection')
    args = parser.parse_args()

    load_and_start(NODE_PATH)
    t = threading.Thread(target=publish_color_sequence, kwargs={'seed': args.seed, 'per_color_pulses': args.pulses, 'noise_prob': args.noise}, daemon=True)
    t.start()
    try:
        # 等待更长时间以允许节点工作线程进行接近/抓取/返回
        time.sleep(4.0 + args.pulses * 0.2)
    except KeyboardInterrupt:
        pass
    rospy.shutdown()
    # 小延迟以确保artifacts被刷新
    time.sleep(0.1)
    summarize_artifacts()

if __name__ == '__main__':
    main()


