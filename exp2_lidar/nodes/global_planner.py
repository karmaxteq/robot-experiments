#!/usr/bin/env python3
"""
Global planner (A*) that reads the latest gmapping npy map snapshot and computes
an A* path from robot origin to a requested goal (x,y in meters).
Publishes /global_plan as a simple JSON string list of waypoints [{"x":..,"y":..},...]
"""
import os
import sys
import time
import json
import heapq
import numpy as np

# 确保项目根目录在 sys.path 中，以便在未设置 PYTHONPATH 时 `import experiments.mock` 工作
HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from experiments.mock import rospy
from experiments.mock.std_msgs.msg import String

MAP_SIZE = 400
RESOLUTION = 0.05
LOGS_DIR = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')

def find_latest_map():
    files = [os.path.join(LOGS_DIR, f) for f in os.listdir(LOGS_DIR) if f.startswith('map_snapshot_') and f.endswith('.npy')]
    if not files:
        return None
    files.sort()
    return files[-1]

def load_grid(mapfile):
    m = np.load(mapfile)
    # 如果 > 0 则被占用
    grid = (m > 0).astype(np.uint8)
    return grid

def world_to_grid(x, y, grid):
    h, w = grid.shape
    ox = w // 2
    oy = h // 2
    gx = int(round(ox + x / RESOLUTION))
    gy = int(round(oy + y / RESOLUTION))
    return gx, gy

def grid_to_world(gx, gy, grid):
    h, w = grid.shape
    ox = w // 2
    oy = h // 2
    x = (gx - ox) * RESOLUTION
    y = (gy - oy) * RESOLUTION
    return x, y

def neighbors(node, grid):
    x, y = node
    h, w = grid.shape
    for dx, dy in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
        nx, ny = x+dx, y+dy
        if 0 <= nx < w and 0 <= ny < h and grid[ny, nx] == 0:
            yield (nx, ny)

def heuristic(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def astar(grid, start, goal):
    open_set = []
    heapq.heappush(open_set, (0+heuristic(start,goal), 0, start))
    came_from = {}
    gscore = {start:0}
    while open_set:
        _, cost, current = heapq.heappop(open_set)
        if current == goal:
            # 重建
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path
        for n in neighbors(current, grid):
            tentative = gscore[current] + np.hypot(n[0]-current[0], n[1]-current[1])
            if n not in gscore or tentative < gscore[n]:
                gscore[n] = tentative
                f = tentative + heuristic(n, goal)
                heapq.heappush(open_set, (f, tentative, n))
                came_from[n] = current
    return None

class GlobalPlanner:
    def __init__(self):
        rospy.init_node('global_planner')
        rospy.Subscriber('/goal', String, self.goal_cb)
        self.pub = rospy.Publisher('/global_plan', String, queue_size=1)
        rospy.loginfo("Global planner started")

    def goal_cb(self, msg):
        try:
            x, y = map(float, msg.data.split(','))
        except Exception:
            rospy.logwarn("GlobalPlanner: invalid goal format")
            return
        mapfile = find_latest_map()
        if not mapfile:
            rospy.logwarn("GlobalPlanner: no map found")
            return
        grid = load_grid(mapfile)
        start = world_to_grid(0.0, 0.0, grid)  # 假设机器人位于地图原点
        goal = world_to_grid(x, y, grid)
        path = astar(grid, start, goal)
        if not path:
            rospy.logwarn("GlobalPlanner: no path found to goal")
            return
        # 平滑路径：简单的滑动平均以减少锯齿状的 A* 输出
        raw = [grid_to_world(gx, gy, grid) for gx, gy in path]
        if len(raw) <= 4:
            smooth = raw
        else:
            smooth = []
            W = 3
            for i in range(len(raw)):
                xs = [raw[j][0] for j in range(max(0, i-W), min(len(raw), i+W+1))]
                ys = [raw[j][1] for j in range(max(0, i-W), min(len(raw), i+W+1))]
                smooth.append((sum(xs)/len(xs), sum(ys)/len(ys)))
        waypoints = [{'x': float(wx), 'y': float(wy)} for wx, wy in smooth]
        self.pub.publish(String(json.dumps(waypoints)))
        rospy.loginfo("GlobalPlanner: published path with %d waypoints", len(waypoints))

def main():
    GlobalPlanner()
    rospy.spin()

if __name__ == '__main__':
    main()


