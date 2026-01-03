#!/usr/bin/env python3
import os
import sys
import time
import threading
import importlib.util
import argparse

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
COMMON_MOCK = os.path.abspath(os.path.join(PROJECT_ROOT, 'experiments', 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

NODES = {
    'depth_image_publisher': os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'nodes', 'depth_image_publisher.py'),
    'color_detection_cv': os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'nodes', 'color_detection_cv.py'),
    'color_picker': os.path.join(PROJECT_ROOT, 'experiments', 'xiaoxueqi_color_picker', 'nodes', 'color_picker_node.py'),
}

def load_and_start(path, name=None):
    spec = importlib.util.spec_from_file_location(name or os.path.basename(path), path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    parser = argparse.ArgumentParser(description="端到端颜色选择器演示（图像 -> 检测器 -> 选择器）")
    parser.add_argument('--image_folder', type=str, default=os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'test_images'))
    parser.add_argument('--delay', type=float, default=0.2)
    args = parser.parse_args()

    rospy.init_node('run_e2e_color_picker')
    # 启动颜色选择器节点
    print("正在启动颜色选择器节点...")
    load_and_start(NODES['color_picker'], name='color_picker_node')
    time.sleep(0.2)
    # 启动启用图像输出的颜色检测CV节点
    print("正在启动启用图像输出的颜色检测CV节点...")
    # 在启动节点之前设置ROS参数（使用私有参数名称）
    import experiments.mock.rospy as mock_rospy
    mock_rospy.set_param('/color_detection_cv/save_outputs', True)
    mock_rospy.set_param('/color_detection_cv/output_dir',
                        os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'frames'))
    load_and_start(NODES['color_detection_cv'], name='color_detection_cv')
    time.sleep(0.2)
    # 启动深度/图像发布器（向CV节点提供图像+深度）
    print("正在启动深度图像发布器（图像 -> /image_raw + /depth_image + /depth）...")
    # 我们将通过导入和使用参数直接调用模块的publish_images_from_folder
    spec = importlib.util.spec_from_file_location('depth_image_publisher', NODES['depth_image_publisher'])
    mod = importlib.util.module_from_spec(spec)
    sys.modules['depth_image_publisher'] = mod
    spec.loader.exec_module(mod)
    # 在线程中运行发布器（它将发布文件夹中的图像然后退出）
    pub_thread = threading.Thread(target=lambda: mod.publish_images_from_folder(args.image_folder, delay=args.delay), daemon=True)
    pub_thread.start()

    try:
        # 等待发布器完成发送帧
        while pub_thread.is_alive():
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass

    # 允许一些时间让选择器完成处理并写入artifacts
    time.sleep(1.0)
    # 如果存在则尝试打印artifacts摘要
    try:
        from experiments.mock import config as mock_config
        rpt_dir = mock_config.ARTIFACTS_DIR
        rpt_file = os.path.join(rpt_dir, 'color_pick_report.jsonl')
        if os.path.exists(rpt_file):
            with open(rpt_file, 'r') as f:
                lines = [l.strip() for l in f.readlines() if l.strip()]
            print("=== Artifact摘要（最后10条记录）===")
            for ln in lines[-10:]:
                print(ln)
        else:
            print("在", rpt_file, "处没有生成artifacts")
    except Exception as e:
        print("无法读取artifacts:", e)

if __name__ == '__main__':
    main()


