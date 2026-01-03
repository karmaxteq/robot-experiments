#!/usr/bin/env python3
"""
DWA 局部规划器（动态窗口方法）- 教学实现。
订阅：
 - /scan (LaserScan) 通过读取 costmap
 - /goal (String x,y)
 - /global_plan (String JSON waypoints) 可选
发布：
 - /cmd_vel (Twist)
"""
import os
import sys
import time
import math
import json
import numpy as np

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from experiments.mock import rospy
from experiments.mock.std_msgs.msg import String
from experiments.mock.geometry_msgs.msg import Twist
import numpy as np

LOGS_DIR = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')

class DWAPlanner:
    def __init__(self):
        rospy.init_node('dwa_local_planner')
        rospy.Subscriber('/goal', String, self.goal_cb)
        rospy.Subscriber('/global_plan', String, self.global_cb)
        self.pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
        self.goal = None
        self.global_plan = []
        # 通过环境变量配置参数
        self.max_v = float(os.getenv('DWA_MAX_V', '0.3'))
        self.max_w = float(os.getenv('DWA_MAX_W', '1.2'))
        self.v_res = float(os.getenv('DWA_V_RES', '0.02'))
        self.w_res = float(os.getenv('DWA_W_RES', '0.1'))
        self.predict_time = 1.0
        self.dt = 0.1
        rospy.loginfo("DWA planner started")
        # 加载最新的 costmap（如果可用）
        self.costmap = None
        self.dt_map = None
        self.resolution = 0.05
        self.origin = None
        self._load_costmap()
        # 周期性循环
        import threading
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()

    def _load_costmap(self):
        try:
            if not os.path.isdir(LOGS_DIR):
                return
            files = [f for f in os.listdir(LOGS_DIR) if f.startswith('costmap')]
            if not files:
                return
            files.sort()
            p = os.path.join(LOGS_DIR, files[-1])
            arr = np.load(p)
            self.costmap = (arr > 0).astype(np.uint8)
            h, w = self.costmap.shape
            self.origin = (w//2, h//2)
            # 使用动态规划计算单元格中的距离变换（欧几里得近似）
            # 一次性计算距离变换并缓存时间戳
            self.dt_map = self._distance_transform(self.costmap)
            self._costmap_mtime = os.path.getmtime(p)
            rospy.loginfo("DWA loaded costmap %s shape=%s", p, self.costmap.shape)
        except Exception as e:
            rospy.logwarn("DWA costmap load failed: %s", str(e))

    def _distance_transform(self, occ):
        # occ: 二进制占用栅格 (1 占用, 0 空闲)
        # 返回单元格中的 float32 距离地图（使用两遍的欧几里得近似）
        h, w = occ.shape
        inf = 1e6
        dt = np.full((h, w), inf, dtype=np.float32)
        # 初始化
        dt[occ == 0] = 0.0
        dt[occ == 1] = 0.0  # 占用区域设为零，然后计算到障碍物的距离
        # 第一遍：使用平方距离计算到最近障碍物的距离
        # 我们将障碍物单元格标记为零，自由区域标记为大值，然后通过类似BFS的DP计算到障碍物的距离
        # 创建障碍物掩码
        obs = (occ == 1)
        # 初始化 dt: 0 for obstacle, large for others
        dt = np.where(obs, 0.0, inf)
        # 第一遍
        for y in range(h):
            for x in range(w):
                if dt[y, x] == 0:
                    continue
                minv = dt[y, x]
                if x > 0:
                    minv = min(minv, dt[y, x-1] + 1)
                    if y > 0:
                        minv = min(minv, dt[y-1, x-1] + math.sqrt(2))
                    if y < h-1:
                        minv = min(minv, dt[y+1, x-1] + math.sqrt(2))
                if y > 0:
                    minv = min(minv, dt[y-1, x] + 1)
                dt[y, x] = minv
        # 第二遍
        for y in range(h-1, -1, -1):
            for x in range(w-1, -1, -1):
                minv = dt[y, x]
                if x < w-1:
                    minv = min(minv, dt[y, x+1] + 1)
                    if y < h-1:
                        minv = min(minv, dt[y+1, x+1] + math.sqrt(2))
                    if y > 0:
                        minv = min(minv, dt[y-1, x+1] + math.sqrt(2))
                if y < h-1:
                    minv = min(minv, dt[y+1, x] + 1)
                dt[y, x] = minv
        return dt

    def goal_cb(self, msg):
        try:
            x, y = map(float, msg.data.split(','))
            self.goal = (x, y)
            rospy.loginfo("DWA goal set: %.2f, %.2f", x, y)
        except Exception:
            rospy.logwarn("DWA invalid goal")

    def global_cb(self, msg):
        try:
            pts = json.loads(msg.data)
            self.global_plan = [(float(p['x']), float(p['y'])) for p in pts]
        except Exception:
            self.global_plan = []

    def _trajectory_cost(self, vx, wz):
        # 前向模拟并计算间隙和航向代价
        x = 0.0; y = 0.0; th = 0.0
        min_dist = float('inf')
        steps = int(self.predict_time / self.dt)
        for _ in range(steps):
            # 积分
            x += vx * math.cos(th) * self.dt
            y += vx * math.sin(th) * self.dt
            th += wz * self.dt
            # 检查 costmap 占用情况
            if self.costmap is not None:
                gx = int(round(self.origin[0] + x / self.resolution))
                gy = int(round(self.origin[1] + y / self.resolution))
                if 0 <= gx < self.costmap.shape[1] and 0 <= gy < self.costmap.shape[0]:
                    # 如果单元格被占用 -> 碰撞
                    if self.costmap[gy, gx]:
                        return float('inf')
                    # 从距离变换到最近障碍物的距离（以单元格为单位）
                    if self.dt_map is not None:
                        cell_dist = float(self.dt_map[gy, gx])
                        d = cell_dist * self.resolution
                        if d < min_dist:
                            min_dist = d
                else:
                    return float('inf')
        # 到目标的航向代价（我们希望最小化到目标的距离并偏好前进速度）
        if self.goal:
            gx, gy = self.goal
            heading = math.hypot(gx - x, gy - y)
        else:
            heading = 0.0
        # 组合代价：偏好较低的航向（到目标的距离）和较高的间隙
        # 分数 = alpha*航向 + beta*(1/(最小距离+epsilon)) - gamma*vx_惩罚 (我们偏好更高的 vx)
        alpha = float(os.getenv('DWA_ALPHA', '1.0'))
        beta = float(os.getenv('DWA_BETA', '1.0'))
        gamma = float(os.getenv('DWA_GAMMA', '0.5'))
        c_clear = 1.0/(min_dist + 1e-3)
        # 鼓励前进运动：减去 gamma * vx（因此更大的 vx -> 更低的分数）
        return alpha * heading + beta * c_clear - gamma * vx

    def _loop(self):
        while not self._stop.is_set():
            self._load_costmap()
            # 采样速度
            best = None
            best_score = float('inf')
            for v in np.arange(0.0, self.max_v + 1e-6, self.v_res):
                for w in np.arange(-self.max_w, self.max_w+1e-6, self.w_res):
                    score = self._trajectory_cost(v, w)
                    if score < best_score:
                        best_score = score
                        best = (v, w)
            if best is None:
                cmd = Twist()
                self.pub.publish(cmd)
            else:
                cmd = Twist()
                cmd.linear.x = best[0]
                cmd.angular.z = best[1]
                self.pub.publish(cmd)
                rospy.loginfo("DWA publish lin=%.3f ang=%.3f score=%.3f", cmd.linear.x, cmd.angular.z, best_score)
            time.sleep(0.2)

def main():
    DWAPlanner()
    rospy.spin()

if __name__ == '__main__':
    main()


