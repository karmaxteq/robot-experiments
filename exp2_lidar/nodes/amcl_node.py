#!/usr/bin/env python3
"""
AMCL-like 粒子滤波定位节点（教学级，完整实现）
订阅：
 - /scan (LaserScan)
 - /cmd_vel (Twist)  [用作里程计增量]
发布：
 - /amcl_pose (String JSON: {"x":..,"y":..,"theta":..,"cov": [...]})

使用最新的 gmapping 地图快照作为占用栅格来评估扫描似然度。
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
from experiments.mock.sensor_msgs.msg import LaserScan
from experiments.mock.geometry_msgs.msg import Twist
from experiments.mock.std_msgs.msg import String

LOGS_DIR = os.path.join(os.getcwd(), 'experiments', 'exp2_lidar', 'logs')
MAP_FILE_POLL = 1.0

class AMCL:
    def __init__(self, num_particles=400):
        rospy.init_node('amcl_node')
        self.num_particles = num_particles
        self.particles = []  # 每个: [x,y,theta,weight]
        self.last_map_mtime = 0
        self.map = None
        self.grid = None
        self.resolution = 0.05
        self.origin = None
        self.scan = None
        self.cmd_vel = None
        self.last_cmd_time = None
        self.pub = rospy.Publisher('/amcl_pose', String, queue_size=1)
        rospy.Subscriber('/scan', LaserScan, self.scan_cb)
        rospy.Subscriber('/cmd_vel', Twist, self.cmd_cb)
        self._init_particles_uniform()
        rospy.loginfo("AMCL node started with %d particles", self.num_particles)
        # 周期性更新
        import threading
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _init_particles_uniform(self):
        # 围绕原点的初始宽分布
        self.particles = []
        for _ in range(self.num_particles):
            x = random.uniform(-2.0, 2.0)
            y = random.uniform(-2.0, 2.0)
            theta = random.uniform(-math.pi, math.pi)
            self.particles.append([x, y, theta, 1.0/self.num_particles])

    def _load_map_if_updated(self):
        try:
            files = [f for f in os.listdir(LOGS_DIR) if f.startswith('map_snapshot_') and f.endswith('.npy')]
            if not files:
                return
            files.sort()
            path = os.path.join(LOGS_DIR, files[-1])
            mtime = os.path.getmtime(path)
            if mtime != self.last_map_mtime:
                self.map = np.load(path)
                # 创建二进制占用栅格
                self.grid = (self.map > 0).astype(np.uint8)
                h, w = self.grid.shape
                self.resolution = 0.05
                self.origin = (w//2, h//2)
                self.last_map_mtime = mtime
                rospy.loginfo("AMCL loaded map %s shape=%s", path, self.grid.shape)
        except Exception as e:
            rospy.logwarn("AMCL map load failed: %s", str(e))

    def scan_cb(self, scan):
        self.scan = scan

    def cmd_cb(self, tw):
        # 存储命令和时间戳用于运动更新
        self.cmd_vel = tw
        self.last_cmd_time = time.time()

    def _motion_update(self, dt):
        if not self.cmd_vel:
            return
        vx = getattr(self.cmd_vel.linear, 'x', 0.0)
        wz = getattr(self.cmd_vel.angular, 'z', 0.0)
        for p in self.particles:
            # 使用 twist 的简单差分驱动近似运动模型
            x, y, th = p[0], p[1], p[2]
            # 应用噪声
            dx = vx * dt + random.gauss(0, 0.01)
            dth = wz * dt + random.gauss(0, 0.01)
            x += dx * math.cos(th) - 0.0
            y += dx * math.sin(th) + 0.0
            th += dth
            p[0], p[1], p[2] = x, y, (th + math.pi) % (2*math.pi) - math.pi

    def _sensor_likelihood(self, particle):
        # 通过投影扫描点的小子集并检查占用情况来计算简单似然度
        if self.grid is None or self.scan is None:
            return 1.0
        x, y, th = particle[0], particle[1], particle[2]
        ranges = self.scan.ranges
        ang = self.scan.angle_min
        lk = 1.0
        count = 0
        for i, r in enumerate(ranges):
            if i % max(1, len(ranges)//20) != 0:
                ang += self.scan.angle_increment
                continue
            if r is None or r <= 0 or math.isinf(r):
                ang += self.scan.angle_increment
                continue
            # 转换到世界坐标系
            wx = x + r * math.cos(th + ang)
            wy = y + r * math.sin(th + ang)
            gx = int(round(self.origin[0] + wx / self.resolution))
            gy = int(round(self.origin[1] + wy / self.resolution))
            if 0 <= gx < self.grid.shape[1] and 0 <= gy < self.grid.shape[0]:
                occ = self.grid[gy, gx]
                # 如果被占用，可能是离障碍物更近：奖励；否则轻微惩罚
                if occ:
                    lk *= 1.2
                else:
                    lk *= 0.9
            else:
                lk *= 0.8
            count += 1
            ang += self.scan.angle_increment
            if lk < 1e-6:
                break
        return lk if count>0 else 1.0

    def _resample(self):
        weights = [p[3] for p in self.particles]
        if sum(weights) <= 0:
            self._init_particles_uniform()
            return
        # 归一化
        s = sum(weights)
        probs = [w/s for w in weights]
        cum = []
        c = 0.0
        for p in probs:
            c += p; cum.append(c)
        new = []
        for i in range(self.num_particles):
            r = random.random()
            idx = next(j for j,v in enumerate(cum) if v>=r)
            x,y,th,_ = self.particles[idx]
            # 小幅抖动
            new.append([x + random.gauss(0,0.01), y + random.gauss(0,0.01), th + random.gauss(0,0.01), 1.0/self.num_particles])
        self.particles = new

    def _estimate_pose(self):
        xs = np.array([p[0] for p in self.particles])
        ys = np.array([p[1] for p in self.particles])
        ths = np.array([p[2] for p in self.particles])
        ws = np.array([p[3] for p in self.particles])
        ws /= ws.sum()
        mx = float(np.sum(xs * ws))
        my = float(np.sum(ys * ws))
        # 角度的圆形均值
        sinm = float(np.sum(np.sin(ths) * ws))
        cosm = float(np.sum(np.cos(ths) * ws))
        mth = math.atan2(sinm, cosm)
        cov = [float(np.var(xs)), float(np.var(ys)), float(np.var(ths))]
        return mx, my, mth, cov

    def _loop(self):
        last_time = time.time()
        while not self._stop.is_set():
            self._load_map_if_updated()
            now = time.time()
            dt = now - last_time
            last_time = now
            # 根据上一个 cmd_vel 进行运动更新
            self._motion_update(dt)
            # 传感器更新
            # 计算权重
            total = 0.0
            for p in self.particles:
                lk = self._sensor_likelihood(p)
                p[3] *= lk
                total += p[3]
            if total <= 0:
                # 重新初始化
                self._init_particles_uniform()
            else:
                # 归一化
                s = sum([p[3] for p in self.particles])
                for p in self.particles:
                    p[3] /= s
                # 如需要则重采样（有效粒子数低）
                ess = 1.0 / sum([p[3]**2 for p in self.particles])
                if ess < self.num_particles / 2.0:
                    self._resample()
            # 估计并发布
            mx, my, mth, cov = self._estimate_pose()
            payload = json.dumps({'x': mx, 'y': my, 'theta': mth, 'cov': cov})
            self.pub.publish(String(payload))
            time.sleep(0.2)

def main():
    AMCL()
    rospy.spin()

if __name__ == '__main__':
    main()


