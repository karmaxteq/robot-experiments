#!/usr/bin/env python3
import os, sys, time, math, json
try:
    import cv2
    import numpy as np
except Exception:
    cv2 = None
    np = None
try:
    from sensor_msgs.msg import Image as RosImage  # type: ignore
    from cv_bridge import CvBridge  # type: ignore
    _HAS_CV_BRIDGE = True
except Exception:
    RosImage = None
    CvBridge = None
    _HAS_CV_BRIDGE = False

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from experiments.mock.std_msgs.msg import String
from experiments.mock.sensor_msgs.msg import Image as MockImage

class Track:
    def __init__(self, tid, bbox, centroid, depth_mm, timestamp):
        self.id = int(tid)
        self.bbox = list(bbox)
        self.centroid = list(centroid)
        self.depth_mm = depth_mm
        self.last_seen = float(timestamp)
        self.hits = 1
        self.age = 1

    def to_dict(self):
        return {'id': self.id, 'bbox': self.bbox, 'centroid': self.centroid, 'depth_mm': self.depth_mm,
                'last_seen': self.last_seen, 'hits': self.hits, 'age': self.age}

class ObjectTrackerNode:
    """
    Simple multi-object tracker using centroid matching and track lifecycle.
    Subscribes to '/depth_camera/detections' (JSON) and optional '/image_raw' for visualization.
    Publishes '/object_tracker/tracks' (JSON).
    """
    def __init__(self):
        rospy.init_node('object_tracker')
        rospy.Subscriber('/depth_camera/detections', String, self.detections_cb)
        rospy.Subscriber('/image_raw', MockImage, self.image_cb)
        # 如果可用，订阅真实的ROS Image话题
        if _HAS_CV_BRIDGE and RosImage is not None:
            try:
                self.bridge = CvBridge()
                rospy.Subscriber('/camera/image_raw', RosImage, self.ros_image_cb)
                rospy.loginfo("ObjectTrackerNode subscribed to /camera/image_raw via cv_bridge")
            except Exception:
                self.bridge = None
                rospy.loginfo("ObjectTrackerNode could not subscribe to ROS Image topic")
        else:
            self.bridge = None
        # 可选的OpenCV每对象跟踪器
        self.use_opencv_tracker = bool(rospy.get_param('~use_opencv_tracker', False))
        self.opencv_trackers = {}  # tid -> 跟踪器实例
        self.pub = rospy.Publisher('/object_tracker/tracks', String, queue_size=1)
        # 参数
        self.max_age = float(rospy.get_param('~max_age_s', 0.8))
        self.match_distance = float(rospy.get_param('~match_distance_px', 80.0))
        self.min_hits = int(rospy.get_param('~min_hits', 1))
        self.save_visual = bool(rospy.get_param('~save_visual', False))
        self.outdir = rospy.get_param('~output_dir', os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'tracker'))
        if self.save_visual:
            try:
                os.makedirs(self.outdir, exist_ok=True)
            except Exception:
                pass
        self.tracks = {}  # id -> 跟踪
        self._next_id = 1
        self.last_image = None
        self.last_image_meta = None
        self.frame_idx = 0
        rospy.loginfo("ObjectTrackerNode started max_age=%.2f match_dist=%.1f save_visual=%s use_opencv_tracker=%s",
                      self.max_age, self.match_distance, str(self.save_visual), str(self.use_opencv_tracker))

    def image_cb(self, msg):
        if cv2 is None or np is None:
            try:
                fname = msg.data.decode('utf-8')
                self.last_image = fname
                self.last_image_meta = (0,0,msg.encoding)
            except Exception:
                self.last_image = None
                self.last_image_meta = None
            return
        try:
            arr = np.frombuffer(msg.data, dtype=np.uint8)
            img = arr.reshape((msg.height, msg.width, 3)).astype(np.uint8)
            self.last_image = img
            self.last_image_meta = (msg.width, msg.height, msg.encoding)
        except Exception:
            self.last_image = None
            self.last_image_meta = None

    def ros_image_cb(self, msg):
        if CvBridge is None or np is None:
            return
        try:
            if not hasattr(self, 'bridge') or self.bridge is None:
                try:
                    self.bridge = CvBridge()
                except Exception:
                    return
            cv_img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
            class _Fake:
                pass
            fm = _Fake()
            h, w = rgb.shape[:2]
            fm.width = int(w)
            fm.height = int(h)
            fm.encoding = 'rgb8'
            fm.data = rgb.tobytes()
            self.image_cb(fm)
        except Exception as e:
            rospy.loginfo("ros_image_cb error: %s", e)

    def detections_cb(self, msg):
        now = time.time()
        try:
            payload = json.loads(msg.data)
        except Exception:
            return
        dets = payload.get('detections', [])
        # 将检测转换为简单列表
        det_list = []
        for d in dets:
            c = d.get('centroid', [0,0])
            b = d.get('bbox', [0,0,0,0])
            depth = d.get('depth_mm', None)
            det_list.append({'centroid': [int(c[0]), int(c[1])], 'bbox':[int(b[0]),int(b[1]),int(b[2]),int(b[3])], 'depth': depth, 'color': d.get('color')})
        # 通过最近质心将检测匹配到现有跟踪
        unmatched_tracks = set(self.tracks.keys())
        assigned = {}
        for det in det_list:
            best_id = None
            best_dist = None
            for tid in list(self.tracks.keys()):
                tr = self.tracks[tid]
                dist = math.hypot(tr.centroid[0]-det['centroid'][0], tr.centroid[1]-det['centroid'][1])
                if best_dist is None or dist < best_dist:
                    best_dist = dist
                    best_id = tid
            if best_dist is not None and best_dist <= self.match_distance:
                # 分配
                tr = self.tracks[best_id]
                tr.bbox = det['bbox']
                tr.centroid = det['centroid']
                tr.depth_mm = det['depth']
                tr.last_seen = now
                tr.hits += 1
                tr.age += 1
                assigned[best_id] = det
                if best_id in unmatched_tracks:
                    unmatched_tracks.remove(best_id)
            else:
                # 创建新跟踪
                tid = self._next_id
                self._next_id += 1
                self.tracks[tid] = Track(tid, det['bbox'], det['centroid'], det['depth'], now)
                # 如果请求且图像可用，初始化OpenCV跟踪器
                if self.use_opencv_tracker and cv2 is not None and self.last_image is not None:
                    try:
                        # 如果可用选择CSRT，否则回退到KCF
                        tracker = None
                        if hasattr(cv2, 'legacy') and hasattr(cv2.legacy, 'TrackerCSRT_create'):
                            tracker = cv2.legacy.TrackerCSRT_create()
                        elif hasattr(cv2, 'TrackerCSRT_create'):
                            tracker = cv2.TrackerCSRT_create()
                        elif hasattr(cv2, 'TrackerKCF_create'):
                            tracker = cv2.TrackerKCF_create()
                        if tracker is not None:
                            bx, by, bw, bh = det['bbox']
                            # last_image是RGB；如果需要，为OpenCV跟踪器转换为BGR
                            try:
                                init_img = cv2.cvtColor(self.last_image, cv2.COLOR_RGB2BGR)
                            except Exception:
                                init_img = self.last_image
                            tracker.init(init_img, (bx, by, bw, bh))
                            self.opencv_trackers[tid] = tracker
                    except Exception as e:
                        rospy.loginfo("Failed to init opencv tracker for tid %s: %s", str(tid), e)
        # 老化和移除旧跟踪
        to_delete = []
        for tid, tr in list(self.tracks.items()):
            if now - tr.last_seen > self.max_age:
                to_delete.append(tid)
        for tid in to_delete:
            del self.tracks[tid]
            if tid in self.opencv_trackers:
                try:
                    del self.opencv_trackers[tid]
                except Exception:
                    pass
        # 准备发布
        out = {'tracks':[tr.to_dict() for tr in self.tracks.values()], 'timestamp': now}
        try:
            self.pub.publish(String(json.dumps(out)))
        except Exception:
            pass
        # 可选地保存可视化
        # 如果启用，每帧也更新OpenCV跟踪器
        if self.use_opencv_tracker and cv2 is not None and self.last_image is not None:
            try:
                img_bgr = None
                try:
                    img_bgr = cv2.cvtColor(self.last_image, cv2.COLOR_RGB2BGR)
                except Exception:
                    img_bgr = self.last_image
                for tid, tracker in list(self.opencv_trackers.items()):
                    try:
                        ok, bbox = tracker.update(img_bgr)
                        if ok:
                            bx, by, bw, bh = [int(v) for v in bbox]
                            tr = self.tracks.get(tid)
                            if tr:
                                tr.bbox = [bx, by, bw, bh]
                                tr.centroid = [bx + bw//2, by + bh//2]
                                tr.last_seen = now
                    except Exception:
                        pass
            except Exception:
                pass
        if self.save_visual and self.last_image is not None and cv2 is not None:
            try:
                vis = self.last_image.copy()
                for tr in self.tracks.values():
                    bx,by,bw,bh = tr.bbox
                    cx,cy = tr.centroid
                    cv2.rectangle(vis, (bx,by), (bx+bw, by+bh), (0,255,255), 2)
                    cv2.putText(vis, f"ID:{tr.id} D:{tr.depth_mm if tr.depth_mm is not None else '-'}", (bx, by-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,0), 1)
                try:
                    vis_bgr = cv2.cvtColor(vis, cv2.COLOR_RGB2BGR)
                except Exception:
                    vis_bgr = vis
                fname = "track_%06d.png" % (self.frame_idx)
                cv2.imwrite(os.path.join(self.outdir, fname), vis_bgr)
                self.frame_idx += 1
            except Exception as e:
                rospy.loginfo("Failed to save tracker visual: %s", e)

def main():
    node = ObjectTrackerNode()
    rospy.spin()

if __name__ == '__main__':
    main()


