#!/usr/bin/env python3
"""
Simple SORT-like tracker.
 - Uses a Kalman filter for centroid (cx,cy) with constant velocity model.
 - Uses greedy IoU assignment between detections and predicted tracks.
 - Provides stable track IDs and publishes JSON similar to object_tracker output.
This implementation is self-contained (numpy only) and intended to be an improvement
over raw centroid matching while remaining dependency-light.
"""
import os, sys, time, math, json
try:
    import numpy as np
except Exception:
    np = None

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.std_msgs.msg import String

def iou_bbox(a, b):
    # a, b 是 [x,y,w,h]
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2 = ax1 + aw
    ay2 = ay1 + ah
    bx2 = bx1 + bw
    by2 = by1 + bh
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = aw * ah
    area_b = bw * bh
    union = area_a + area_b - inter
    if union <= 0:
        return 0.0
    return inter / union

class KalmanCentroid:
    def __init__(self, cx, cy, dt=1.0):
        # 状态 [cx, cy, vx, vy]
        self.dt = float(dt)
        self.x = np.array([cx, cy, 0.0, 0.0], dtype=np.float32)
        # 简单协方差
        self.P = np.eye(4, dtype=np.float32) * 10.0
        # 过程噪声
        q = 1.0
        self.Q = np.eye(4, dtype=np.float32) * q
        # 测量噪声
        r = 5.0
        self.R = np.eye(2, dtype=np.float32) * r
        # 测量矩阵
        self.H = np.array([[1,0,0,0],[0,1,0,0]], dtype=np.float32)
        # 状态转移
        self.F = np.array([[1,0,self.dt,0],[0,1,0,self.dt],[0,0,1,0],[0,0,0,1]], dtype=np.float32)

    def predict(self):
        self.x = self.F.dot(self.x)
        self.P = self.F.dot(self.P).dot(self.F.T) + self.Q
        return self.x.copy()

    def update(self, cx, cy):
        z = np.array([cx, cy], dtype=np.float32)
        y = z - self.H.dot(self.x)
        S = self.H.dot(self.P).dot(self.H.T) + self.R
        K = self.P.dot(self.H.T).dot(np.linalg.inv(S))
        self.x = self.x + K.dot(y)
        I = np.eye(self.P.shape[0], dtype=np.float32)
        self.P = (I - K.dot(self.H)).dot(self.P)

class SortTrack:
    def __init__(self, tid, bbox, timestamp):
        self.id = int(tid)
        x, y, w, h = bbox
        cx = x + w/2.0
        cy = y + h/2.0
        self.kf = KalmanCentroid(cx, cy)
        self.bbox = list(bbox)
        self.last_seen = float(timestamp)
        self.age = 1
        self.hits = 1

    def predict(self):
        state = self.kf.predict()
        cx, cy = float(state[0]), float(state[1])
        # 保持边界框大小
        x, y, w, h = self.bbox
        x = cx - w/2.0
        y = cy - h/2.0
        self.bbox = [int(round(x)), int(round(y)), int(round(w)), int(round(h))]
        return self.bbox

    def update(self, bbox, timestamp):
        x, y, w, h = bbox
        cx = x + w/2.0
        cy = y + h/2.0
        self.kf.update(cx, cy)
        self.bbox = list(map(int, bbox))
        self.last_seen = float(timestamp)
        self.hits += 1
        self.age += 1

class SortTrackerNode:
    def __init__(self):
        rospy.init_node('sort_tracker')
        rospy.Subscriber('/depth_camera/detections', String, self.detections_cb)
        self.pub = rospy.Publisher('/object_tracker/sort_tracks', String, queue_size=1)
        self.max_age = float(rospy.get_param('~max_age_s', 0.8))
        self.iou_threshold = float(rospy.get_param('~iou_threshold', 0.3))
        self.tracks = {}
        self._next_id = 1
        rospy.loginfo("SortTrackerNode started max_age=%.2f iou_thresh=%.2f", self.max_age, self.iou_threshold)

    def detections_cb(self, msg):
        now = time.time()
        try:
            payload = json.loads(msg.data)
        except Exception:
            return
        dets = payload.get('detections', [])
        det_bboxes = []
        det_meta = []
        for d in dets:
            b = d.get('bbox', [0,0,0,0])
            det_bboxes.append([int(b[0]), int(b[1]), int(b[2]), int(b[3])])
            det_meta.append(d)

        # 预测现有跟踪
        for tid, tr in self.tracks.items():
            tr.predict()

        # 通过IoU（贪婪）将检测匹配到跟踪
        unmatched_dets = set(range(len(det_bboxes)))
        matched_pairs = []
        # 计算IoU矩阵
        iou_matrix = {}
        for i, db in enumerate(det_bboxes):
            for tid, tr in self.tracks.items():
                val = iou_bbox(db, tr.bbox)
                if val > 0:
                    iou_matrix[(i, tid)] = val
        # 贪婪匹配
        used_tracks = set()
        for (i, tid), val in sorted(iou_matrix.items(), key=lambda x: -x[1]):
            if i in unmatched_dets and tid not in used_tracks and val >= self.iou_threshold:
                matched_pairs.append((i, tid))
                unmatched_dets.remove(i)
                used_tracks.add(tid)

        # 更新匹配的
        for i, tid in matched_pairs:
            self.tracks[tid].update(det_bboxes[i], now)

        # 为未匹配的检测创建新跟踪
        for i in list(unmatched_dets):
            tid = self._next_id
            self._next_id += 1
            self.tracks[tid] = SortTrack(tid, det_bboxes[i], now)

        # 移除旧跟踪
        to_del = []
        for tid, tr in list(self.tracks.items()):
            if now - tr.last_seen > self.max_age:
                to_del.append(tid)
        for tid in to_del:
            del self.tracks[tid]

        out = {'tracks':[{'id': tr.id, 'bbox': tr.bbox, 'last_seen': tr.last_seen, 'hits': tr.hits} for tr in self.tracks.values()], 'timestamp': now}
        try:
            self.pub.publish(String(json.dumps(out)))
        except Exception:
            pass

def main():
    if np is None:
        print("numpy required for sort_tracker")
        return
    node = SortTrackerNode()
    rospy.spin()

if __name__ == '__main__':
    main()


