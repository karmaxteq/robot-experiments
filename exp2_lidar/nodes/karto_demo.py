#!/usr/bin/env python3
import os, sys, time

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
import numpy as np
try:
    import matplotlib.pyplot as plt
    _HAS_PLT = True
except Exception:
    _HAS_PLT = False

LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)
PNG_DIR = os.path.join(LOGS_DIR, 'pngs')
os.makedirs(PNG_DIR, exist_ok=True)

def main():
    rospy.init_node('karto_demo')
    rospy.loginfo("Karto demo (teaching) started")
    # 模拟构建小的占用地图并保存快照以进行比较
    try:
        MAP_SIZE = 200
        m = np.zeros((MAP_SIZE, MAP_SIZE), dtype=np.uint8)
        # 绘制用于可视化的合成障碍物环
        cx, cy = MAP_SIZE // 2, MAP_SIZE // 2
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                dx = x - cx; dy = y - cy
                d = (dx*dx + dy*dy)**0.5
                if 30 < d < 35:
                    m[y, x] = 255
        ts = int(time.time())
        fname = os.path.join(LOGS_DIR, f'karto_map_{ts}.npy')
        np.save(fname, m)
        rospy.loginfo("Karto demo saved synthetic map: %s", fname)
        if _HAS_PLT:
            try:
                png = os.path.join(PNG_DIR, f'karto_map_{ts}.png')
                plt.imsave(png, m, cmap='gray')
                rospy.loginfo("Karto demo saved PNG: %s", png)
            except Exception:
                pass
    except Exception as e:
        rospy.logwarn("Karto demo failed to generate map: %s", str(e))
    # 快速完成（教学演示）
    time.sleep(0.2)
    rospy.loginfo("Karto demo finished")

if __name__ == '__main__':
    main()


