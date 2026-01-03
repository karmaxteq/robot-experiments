#!/usr/bin/env python3
"""
Costmap 节点：从 /scan 构建滚动占用栅格，并将最新的 npy 保存到 logs/costmap.npy。
这是一个用于教学目的的简单局部 costmap（不是完整的 ROS costmap_2d）。
"""
import os
import time
import math
import numpy as np
from experiments.mock import rospy
from experiments.mock.sensor_msgs.msg import LaserScan

LOGS_DIR = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)

MAP_SIZE = 200
RESOLUTION = 0.05
ORIGIN = MAP_SIZE // 2
INFLATE = 2  # 单元格

class CostmapNode:
    def __init__(self):
        rospy.init_node('costmap_node')
        rospy.Subscriber('/scan', LaserScan, self.scan_cb)
        self.grid = np.zeros((MAP_SIZE, MAP_SIZE), dtype=np.uint8)
        self.last_time = time.time()
        rospy.loginfo("Costmap node started")

    def scan_cb(self, scan):
        # 清除瞬态栅格
        self.grid.fill(0)
        ang = scan.angle_min
        for r in scan.ranges:
            if r and r > 0 and not math.isinf(r):
                x = r * math.cos(ang)
                y = r * math.sin(ang)
                ix = int(ORIGIN + x / RESOLUTION)
                iy = int(ORIGIN + y / RESOLUTION)
                if 0 <= ix < MAP_SIZE and 0 <= iy < MAP_SIZE:
                    self.grid[iy, ix] = 255
                    # 膨胀
                    for dx in range(-INFLATE, INFLATE+1):
                        for dy in range(-INFLATE, INFLATE+1):
                            nx, ny = ix+dx, iy+dy
                            if 0 <= nx < MAP_SIZE and 0 <= ny < MAP_SIZE:
                                self.grid[ny, nx] = 255
            ang += scan.angle_increment

        # 保存带时间戳的 costmap 和最新的快照
        ts = int(time.time())
        p = os.path.join(LOGS_DIR, 'costmap_latest.npy')
        np.save(p, self.grid)
        # 定期完整保存
        if time.time() - self.last_time > 5.0:
            fname = os.path.join(LOGS_DIR, f'costmap_{ts}.npy')
            np.save(fname, self.grid)
            self.last_time = time.time()
            rospy.loginfo("Saved costmap snapshot: %s", fname)

def main():
    CostmapNode()
    rospy.spin()

if __name__ == '__main__':
    main()


