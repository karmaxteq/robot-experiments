#!/usr/bin/env python3
"""
RRT Explorer (teaching-grade)
- Reads latest gmapping snapshot (npy), treats non-zero cells as obstacles.
- Plans from robot origin (0,0) to requested /goal (String "x,y") using RRT in world meters.
- Publishes /global_plan as JSON string list of waypoints [{"x":..,"y":..},...]
- Saves plan to logs/plans/rrt_plan_<ts>.json
"""
import os
import sys
import time
import math
import json
import random
import numpy as np

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from experiments.mock import rospy
from experiments.mock.std_msgs.msg import String

LOGS_DIR = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')
PLANS_DIR = os.path.join(LOGS_DIR, 'plans')
os.makedirs(PLANS_DIR, exist_ok=True)

RESOLUTION = 0.05

def find_latest_map():
    try:
        files = [f for f in os.listdir(LOGS_DIR) if f.startswith('map_snapshot_') and f.endswith('.npy')]
        if not files:
            return None
        files.sort()
        return os.path.join(LOGS_DIR, files[-1])
    except Exception:
        return None

def load_occupancy(mapfile):
    m = np.load(mapfile)
    occ = (m > 0).astype(np.uint8)
    return occ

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

class RRTExplorer:
    def __init__(self):
        rospy.init_node('rrt_explorer')
        rospy.Subscriber('/goal', String, self.goal_cb)
        self.pub = rospy.Publisher('/global_plan', String, queue_size=1)
        self.max_iters = int(os.getenv('RRT_MAX_ITERS', '1500'))
        self.step_size = float(os.getenv('RRT_STEP', '0.4'))  # 米
        self.goal_tolerance = float(os.getenv('RRT_GOAL_TOL', '0.25'))
        self.map = None
        self.grid = None
        self.last_map_mtime = 0
        self.goal = None
        rospy.loginfo("RRT Explorer started")

    def _load_map_if_needed(self):
        path = find_latest_map()
        if not path:
            return False
        try:
            mtime = os.path.getmtime(path)
            if mtime != self.last_map_mtime:
                self.map = np.load(path)
                self.grid = (self.map > 0).astype(np.uint8)
                self.last_map_mtime = mtime
                rospy.loginfo("RRT loaded map %s shape=%s", path, self.grid.shape)
            return True
        except Exception as e:
            rospy.logwarn("RRT failed to load map: %s", str(e))
            return False

    def goal_cb(self, msg):
        try:
            x, y = map(float, msg.data.split(','))
            self.goal = (x, y)
            rospy.loginfo("RRT goal received: %.2f, %.2f", x, y)
            self._plan_and_publish()
        except Exception:
            rospy.logwarn("RRT: invalid goal format")

    def _collision_free_point(self, x, y):
        if self.grid is None:
            return False
        gx, gy = world_to_grid(x, y, self.grid)
        if 0 <= gx < self.grid.shape[1] and 0 <= gy < self.grid.shape[0]:
            return self.grid[gy, gx] == 0
        return False

    def _collision_free_segment(self, x1, y1, x2, y2):
        # 沿着线段采样并检查占用情况
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / (RESOLUTION * 0.8)))
        for i in range(steps + 1):
            t = i / float(steps)
            x = x1 + (x2 - x1) * t
            y = y1 + (y2 - y1) * t
            if not self._collision_free_point(x, y):
                return False
        return True

    def _nearest(self, tree, x, y):
        best = None
        best_d = float('inf')
        for idx, (px, py, parent) in enumerate(tree):
            d = (px - x)**2 + (py - y)**2
            if d < best_d:
                best_d = d
                best = (idx, px, py)
        return best

    def _steer(self, from_x, from_y, to_x, to_y):
        dx = to_x - from_x
        dy = to_y - from_y
        d = math.hypot(dx, dy)
        if d <= self.step_size:
            return to_x, to_y
        scale = self.step_size / d
        return from_x + dx * scale, from_y + dy * scale

    def _random_sample(self):
        # 在地图世界边界内采样，基于栅格大小（如果可用）
        if self.grid is None:
            return (random.uniform(-5, 5), random.uniform(-5, 5))
        h, w = self.grid.shape
        x_min = -(w//2) * RESOLUTION
        x_max = (w//2) * RESOLUTION
        y_min = -(h//2) * RESOLUTION
        y_max = (h//2) * RESOLUTION
        return (random.uniform(x_min, x_max), random.uniform(y_min, y_max))

    def _construct_path(self, tree, goal_idx):
        path = []
        idx = goal_idx
        while idx is not None:
            x, y, parent = tree[idx]
            path.append((x, y))
            idx = parent
        path.reverse()
        return path

    def _smooth_path(self, path):
        if len(path) < 3:
            return path
        # 简单的捷径平滑
        out = [path[0]]
        i = 0
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1:
                if self._collision_free_segment(path[i][0], path[i][1], path[j][0], path[j][1]):
                    break
                j -= 1
            out.append(path[j])
            i = j
        return out

    def _plan_and_publish(self):
        if not self._load_map_if_needed():
            rospy.logwarn("RRT: no map available for planning")
            return
        if self.goal is None:
            return
        goal_x, goal_y = self.goal
        start = (0.0, 0.0)
        if not self._collision_free_point(goal_x, goal_y):
            rospy.logwarn("RRT: goal in collision")
            return
        tree = [(start[0], start[1], None)]
        goal_idx = None
        for it in range(self.max_iters):
            sx, sy = self._random_sample()
            nid, nx, ny = self._nearest(tree, sx, sy)
            newx, newy = self._steer(nx, ny, sx, sy)
            if not self._collision_free_segment(nx, ny, newx, newy):
                continue
            tree.append((newx, newy, nid))
            # 检查目标到达
            if math.hypot(newx - goal_x, newy - goal_y) <= self.goal_tolerance:
                # 尝试连接到目标
                if self._collision_free_segment(newx, newy, goal_x, goal_y):
                    tree.append((goal_x, goal_y, len(tree)-1))
                    goal_idx = len(tree) - 1
                    rospy.loginfo("RRT: goal reached in %d iters", it)
                    break
        if goal_idx is None:
            rospy.logwarn("RRT: failed to find path within iterations")
            return
        raw = self._construct_path(tree, goal_idx)
        smooth = self._smooth_path(raw)
        waypoints = [{'x': float(x), 'y': float(y)} for x, y in smooth]
        try:
            self.pub.publish(String(json.dumps(waypoints)))
            ts = int(time.time())
            fname = os.path.join(PLANS_DIR, f'rrt_plan_{ts}.json')
            with open(fname, 'w') as f:
                json.dump(waypoints, f)
            rospy.loginfo("RRT published plan with %d waypoints and saved %s", len(waypoints), fname)
        except Exception as e:
            rospy.logwarn("RRT: publish/save failed: %s", str(e))

def main():
    RRTExplorer()
    rospy.spin()

if __name__ == '__main__':
    main()


