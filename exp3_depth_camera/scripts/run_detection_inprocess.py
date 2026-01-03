#!/usr/bin/env python3
import os, sys, threading, time, argparse

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

def start_module(module_path, target='main', kwargs=None):
    """Import module and start its `main` (or target) in a daemon thread."""
    mod = __import__(module_path, fromlist=['*'])
    func = getattr(mod, target)
    if kwargs:
        t = threading.Thread(target=lambda: func(**kwargs), daemon=True)
    else:
        t = threading.Thread(target=func, daemon=True)
    t.start()
    return mod, t

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--save-outputs', action='store_true', help='enable saving visual outputs')
    p.add_argument('--delay', type=float, default=0.25, help='delay between published frames')
    p.add_argument('--image-folder', default=os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'test_images'))
    args = p.parse_args()

    # 设置模拟参数（与experiments/mock/rospy一起工作）
    try:
        rospy.set_param('~save_outputs', bool(args.save_outputs))
        outdir = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs')
        rospy.set_param('~output_dir', os.path.join(outdir, 'frames'))
    except Exception:
        pass

    rospy.loginfo("Starting in-process detection demo. save_outputs=%s delay=%.2f folder=%s",
                  str(args.save_outputs), args.delay, args.image_folder)

    # 启动模块：检测器、跟踪器、控制器
    modules = [
        'experiments.exp3_depth_camera.nodes.color_detection_cv',
        'experiments.exp3_depth_camera.nodes.object_tracker',
        'experiments.exp3_depth_camera.nodes.visual_follow_controller',
    ]
    threads = []
    for m in modules:
        try:
            _, t = start_module(m)
            threads.append((m, t))
            time.sleep(0.05)
        except Exception as e:
            rospy.loginfo("Failed to start module %s: %s", m, e)

    # 在当前进程中启动图像发布器（阻塞）
    try:
        pub_mod = __import__('experiments.exp3_depth_camera.nodes.depth_image_publisher', fromlist=['*'])
        pub_mod.publish_images_from_folder(args.image_folder, delay=args.delay)
    except Exception as e:
        rospy.loginfo("Failed to publish images: %s", e)

    # 给节点时间处理并刷新输出
    time.sleep(0.5)
    rospy.loginfo("In-process detection demo finished")

if __name__ == '__main__':
    main()


