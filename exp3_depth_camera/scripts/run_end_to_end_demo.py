#!/usr/bin/env python3
import os, sys, threading, time, json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

def start_module(module_path, target='main'):
    mod = __import__(module_path, fromlist=['*'])
    func = getattr(mod, target)
    t = threading.Thread(target=func, daemon=True)
    t.start()
    return mod, t

def main():
    rospy.loginfo("Starting end-to-end depth camera demo (in-process)")
    # 启动标定（运行一次并返回）
    try:
        mod_calib = __import__('experiments.exp3_depth_camera.nodes.depth_camera_calib', fromlist=['*'])
        t_calib = threading.Thread(target=mod_calib.main, daemon=True)
        t_calib.start()
    except Exception:
        rospy.loginfo("Could not start calibration module in-process")
    # 启动检测器、跟踪器和发布器
    detectors = [
        'experiments.exp3_depth_camera.nodes.color_detection_cv',
        'experiments.exp3_depth_camera.nodes.color_tracker_node',
    ]
    for d in detectors:
        try:
            start_module(d)
            time.sleep(0.1)
        except Exception:
            rospy.loginfo("Failed to start %s", d)
    # 启动图像发布器（从test_images发送图像）
    try:
        pub_mod = __import__('experiments.exp3_depth_camera.nodes.depth_image_publisher', fromlist=['*'])
        folder = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'test_images')
        # 发布图像（阻塞）而其他节点在后台运行
        pub_mod.publish_images_from_folder(folder, delay=0.4)
    except Exception:
        rospy.loginfo("Failed to publish images for demo")
    # 给节点时间处理最后帧
    time.sleep(1.0)
    rospy.loginfo("End-to-end demo finished")

if __name__ == '__main__':
    main()


