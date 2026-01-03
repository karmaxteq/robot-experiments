#!/usr/bin/env python3
import os, sys, time
import glob
try:
    import numpy as np
    from PIL import Image
except Exception:
    Image = None
    np = None

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.sensor_msgs.msg import Image as MockImage
from experiments.mock.std_msgs.msg import Int16, String

def publish_images_from_folder(folder, delay=0.2):
    files = sorted(glob.glob(os.path.join(folder, '*.png')) + glob.glob(os.path.join(folder, '*.jpg')))
    if not files:
        rospy.loginfo("No image files found in %s", folder)
        return
    for f in files:
        if Image is None:
            # 仅发送文件名
            rospy.bus.publish('/image_raw', MockImage(width=0, height=0, encoding='rgb8', data=str(f).encode('utf-8')))
            rospy.loginfo("Published image path %s", f)
        else:
            im = Image.open(f).convert('RGB')
            arr = np.array(im)
            h, w = arr.shape[:2]
            data = arr.tobytes()
            rospy.bus.publish('/image_raw', MockImage(width=w, height=h, encoding='rgb8', data=data))
            rospy.loginfo("Published image frame %s (%dx%d)", f, w, h)
        # 发布深度模拟作为平均深度和合成深度图像
        try:
            # 如果实际深度不可用，从亮度或简单梯度导出合成深度图
            if np is not None:
                # 使用绿色通道强度作为代理，然后缩放到毫米
                gray = arr[:,:,1].astype(np.float32)
                # 归一化并反转以模拟更近的对象具有更大的值
                norm = (gray - gray.min()) / (gray.ptp() + 1e-6)
                depth_mm = (1000.0 + (1.0 - norm) * 2000.0).astype(np.uint16)  # 1000..3000 mm
                depth_bytes = depth_mm.tobytes()
                # 以编码'16UC1'发布深度图像
                rospy.bus.publish('/depth_image', MockImage(width=w, height=h, encoding='16UC1', data=depth_bytes))
                mean_depth = int(float(depth_mm.mean() // 1))
            else:
                mean_depth = 50
        except Exception:
            mean_depth = 50
        rospy.bus.publish('/depth', Int16(mean_depth))
        time.sleep(delay)

def main():
    rospy.init_node('depth_image_publisher')
    folder = rospy.get_param('~image_folder', os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'test_images'))
    publish_images_from_folder(folder, delay=float(rospy.get_param('~delay', 0.2)))

if __name__ == '__main__':
    main()


