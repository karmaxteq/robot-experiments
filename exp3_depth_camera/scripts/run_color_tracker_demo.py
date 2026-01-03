#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

NODE_PATH = os.path.join(HERE, 'nodes', 'color_tracker_node.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('color_tracker_node', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['color_tracker_node'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def publish_sequence():
    time.sleep(0.2)
    # 噪声序列：红色频繁出现但带有噪声
    seq = ['red','noise','red','blue','red','red','green','red']
    from experiments.mock.std_msgs.msg import String as MockString, Int16 as MockInt16
    import json
    for i, s in enumerate(seq):
        # 以JSON格式创建检测消息
        if s == 'red':
            detections = [{
                'color': 'red',
                'area': 1500.0,
                'bbox': [100, 100, 120, 120],
                'centroid': [160, 120],
                'depth_mm': 1100
            }]
            depth = 1100
        elif s == 'blue':
            detections = [{
                'color': 'blue',
                'area': 1200.0,
                'bbox': [200, 100, 100, 100],
                'centroid': [250, 150],
                'depth_mm': 1300
            }]
            depth = 1300
        elif s == 'green':
            detections = [{
                'color': 'green',
                'area': 1400.0,
                'bbox': [50, 80, 110, 110],
                'centroid': [105, 135],
                'depth_mm': 1000
            }]
            depth = 1000
        else:  # 噪声
            detections = []
            depth = 50

        payload = {'detections': detections, 'timestamp': time.time()}
        json_msg = json.dumps(payload)

        rospy = __import__('experiments.mock.rospy', fromlist=['bus']).bus
        rospy.publish('/depth_camera/detections', MockString(json_msg))
        rospy.publish('/depth', MockInt16(depth))
        time.sleep(0.15)

def main():
    # 启动跟踪器节点
    mod, node_thread = load_and_start(NODE_PATH)
    time.sleep(0.1)  # 给节点初始化时间

    # 开始发布序列
    pub_thread = threading.Thread(target=publish_sequence, daemon=True)
    pub_thread.start()

    # 等待完成
    try:
        time.sleep(3.0)  # 等待更长时间以处理所有消息
        pub_thread.join(timeout=1.0)
    except KeyboardInterrupt:
        pass

    # 关闭
    try:
        import experiments.mock.rospy as rospy
        if hasattr(rospy, 'shutdown'):
            rospy.shutdown()
    except:
        pass

if __name__ == '__main__':
    main()


