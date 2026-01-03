#!/usr/bin/env python3
import os, sys, time, json
try:
    import cv2
    import numpy as np
except Exception:
    cv2 = None
    np = None
# 尝试支持真实的ROS sensor_msgs + cv_bridge（如果可用）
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
from experiments.mock.sensor_msgs.msg import Image as MockImage
from experiments.mock.std_msgs.msg import String, Int16

class ColorDetectionCV:
    """
    Detect multiple colors (red, green, blue), compute bounding box and centroid.
    Publish structured detection JSON on '/depth_camera/detections'.
    If a depth image is available on '/depth_image' it will be used to sample per-pixel depth.
    """
    def __init__(self):
        rospy.init_node('color_detection_cv')
        rospy.Subscriber('/image_raw', MockImage, self.image_cb)
        # 如果可用，订阅真实的ROS Image话题
        if _HAS_CV_BRIDGE and RosImage is not None:
            try:
                self.bridge = CvBridge()
                rospy.Subscriber('/camera/image_raw', RosImage, self.ros_image_cb)
                rospy.loginfo("ColorDetectionCV subscribed to /camera/image_raw via cv_bridge")
            except Exception:
                self.bridge = None
                rospy.loginfo("ColorDetectionCV could not subscribe to ROS Image topic")
        rospy.Subscriber('/depth_image', MockImage, self.depth_image_cb)
        rospy.Subscriber('/depth', Int16, self.depth_scalar_cb)
        self.pub = rospy.Publisher('/depth_camera/detections', String, queue_size=1)
        self.last_depth_image = None
        self.last_depth_image_meta = None  # (w,h,encoding)
        self.last_depth_scalar = None
        # 输出保存配置 - 为演示强制启用
        self.save_outputs = bool(rospy.get_param('~save_outputs', True))  # 默认值为True用于演示
        default_out = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'frames')
        self.output_dir = rospy.get_param('~output_dir', default_out)
        if self.save_outputs:
            try:
                os.makedirs(self.output_dir, exist_ok=True)
            except Exception:
                pass
        self.report = []
        self.frame_counter = 0
        # 自适应阈值学习
        self.color_stats = {'red': [], 'green': [], 'blue': []}
        self.adaptation_window = 10  # 适应帧数
        rospy.loginfo("ColorDetectionCV started (OpenCV %s) save_outputs=%s out=%s",
                      cv2.__version__ if cv2 else 'not available', str(self.save_outputs), self.output_dir)

    def depth_scalar_cb(self, msg):
        try:
            self.last_depth_scalar = int(msg.data)
        except Exception:
            self.last_depth_scalar = None

    def depth_image_cb(self, msg):
        """
        Expecting encoding '16UC1' and data as uint16 little-endian bytes.
        """
        if cv2 is None or np is None:
            return
        try:
            w, h = int(msg.width), int(msg.height)
            if msg.encoding.startswith('16'):
                arr = np.frombuffer(msg.data, dtype=np.uint16).reshape((h, w))
                self.last_depth_image = arr
                self.last_depth_image_meta = (w, h, msg.encoding)
            else:
                # 深度图像不支持的编码
                self.last_depth_image = None
                self.last_depth_image_meta = None
        except Exception:
            self.last_depth_image = None
            self.last_depth_image_meta = None

    def ros_image_cb(self, msg):
        """
        Callback for real ROS Image messages using cv_bridge. Converts to RGB ndarray and reuses image_cb logic.
        """
        if CvBridge is None or np is None:
            return
        try:
            if not hasattr(self, 'bridge') or self.bridge is None:
                # 如果可能，尝试创建桥接
                try:
                    self.bridge = CvBridge()
                except Exception:
                    return
            cv_img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            # 将BGR转换为RGB以重用相同的管道
            rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
            # 构建一个带有必需字段的假MockImage-like对象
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

    def image_cb(self, msg):
        if cv2 is None or np is None:
            # 回退：如果存在文件名字符串，则发布简单标签
            try:
                fname = msg.data.decode('utf-8')
                label = 'red' if 'red' in fname else ('green' if 'green' in fname else 'unknown')
                payload = {'color':label}
                self.pub.publish(String(json.dumps(payload)))
            except Exception:
                self.pub.publish(String(json.dumps({'color':'none'})))
            return
        try:
            arr = np.frombuffer(msg.data, dtype=np.uint8)
            img = arr.reshape((msg.height, msg.width, 3)).astype(np.uint8)
            # MockImage中的消息图像是RGB；确保格式一致（我们期望RGB）
            # 如果图像形状显示为BGR，调用者必须适应；下游代码假设RGB
            hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
            detections = []
            # 使用自适应阈值的增强颜色范围
            color_ranges = self._get_adaptive_color_ranges(hsv, img)
            for color, ranges in color_ranges.items():
                mask = None
                for low, high in ranges:
                    lowa = np.array(low, dtype=np.uint8)
                    higha = np.array(high, dtype=np.uint8)
                    if mask is None:
                        mask = cv2.inRange(hsv, lowa, higha)
                    else:
                        mask = cv2.bitwise_or(mask, cv2.inRange(hsv, lowa, higha))
                # 形态学操作清理
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5,5))
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if not contours:
                    continue
                # 选择最大轮廓
                c = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(c)
                if area < 100:  # 忽略小区域
                    continue
                x,y,w_box,h_box = cv2.boundingRect(c)
                M = cv2.moments(c)
                if M.get('m00',0) == 0:
                    cx, cy = x + w_box//2, y + h_box//2
                else:
                    cx = int(M['m10']/M['m00'])
                    cy = int(M['m01']/M['m00'])
                depth_mm = None
                # 使用多种过滤方法的增强深度采样
                depth_mm = self._sample_depth_enhanced(cx, cy, msg.width, msg.height)
                if depth_mm is None and self.last_depth_scalar is not None:
                    depth_mm = int(self.last_depth_scalar)
                detection = {
                    'color': color,
                    'area': float(area),
                    'bbox': [int(x), int(y), int(w_box), int(h_box)],
                    'centroid': [int(cx), int(cy)],
                    'depth_mm': depth_mm
                }
                detections.append(detection)
            payload = {'detections': detections, 'timestamp': time.time()}
            self.pub.publish(String(json.dumps(payload)))
            # 可选地保存可视化和追加到报告
            if self.save_outputs and cv2 is not None and detections:
                try:
                    vis = img.copy()
                    for det in detections:
                        bx, by, bw, bh = det.get('bbox', [0,0,0,0])
                        cx, cy = det.get('centroid', [0,0])
                        depth_mm = det.get('depth_mm', None)
                        color = det.get('color', 'obj')
                        # 绘制边界框
                        cv2.rectangle(vis, (bx, by), (bx+bw, by+bh), (0,255,0), 2)
                        # 绘制质心
                        cv2.circle(vis, (cx, cy), 4, (255,0,0), -1)
                        # 标签
                        label = f"{color} {depth_mm if depth_mm is not None else ''}"
                        cv2.putText(vis, label, (bx, by-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
                    # 将RGB转换为BGR以通过cv2保存
                    try:
                        vis_bgr = cv2.cvtColor(vis, cv2.COLOR_RGB2BGR)
                    except Exception:
                        vis_bgr = vis
                    fname = "frame_%06d.png" % (self.frame_counter)
                    outpath = os.path.join(self.output_dir, fname)
                    cv2.imwrite(outpath, vis_bgr)
                    # 追加报告条目
                    entry = {'file': fname, 'timestamp': time.time(), 'detections': detections}
                    self.report.append(entry)
                    # 增量写入报告JSON
                    try:
                        rpt_path = os.path.join(self.output_dir, 'report.json')
                        with open(rpt_path, 'w') as fh:
                            json.dump(self.report, fh, indent=2)
                    except Exception:
                        pass
                    self.frame_counter += 1
                except Exception as e:
                    rospy.loginfo("Failed to save visualization: %s", e)
            rospy.loginfo("Published %d detections", len(detections))
        except Exception as e:
            rospy.loginfo("ColorDetectionCV error: %s", e)
            try:
                self.pub.publish(String(json.dumps({'detections': []})))
            except Exception:
                pass

    def _get_adaptive_color_ranges(self, hsv, rgb):
        """
        Adaptive color range detection using histogram analysis and statistical methods.
        Learns optimal thresholds from image statistics over time.
        """
        # 基础范围（回退）
        base_ranges = {
            'red': [((0, 100, 50), (10, 255, 255)), ((160,100,50),(179,255,255))],
            'green': [((40, 50, 50), (80, 255, 255))],
            'blue': [((100, 80, 50), (140, 255, 255))]
        }

        try:
            # 计算颜色直方图用于自适应阈值
            h_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
            s_hist = cv2.calcHist([hsv], [1], None, [256], [0, 256])
            v_hist = cv2.calcHist([hsv], [2], None, [256], [0, 256])

            # 在色调直方图中查找峰值用于颜色检测
            adaptive_ranges = {}

            # 红色颜色检测（处理环绕）
            h_peaks = self._find_histogram_peaks(h_hist.flatten(), threshold=0.1)
            red_ranges = []
            for peak in h_peaks:
                if peak < 15 or peak > 165:  # 红色色调
                    # 自适应饱和度和值阈值
                    s_peak_idx = np.argmax(s_hist[100:200]) + 100  # 在中范围内查找S峰值
                    v_peak_idx = np.argmax(v_hist[50:150]) + 50    # 在中范围内查找V峰值

                    low_h = max(0, peak - 10)
                    high_h = min(179, peak + 10)
                    low_s = max(30, s_peak_idx - 30)
                    high_s = min(255, s_peak_idx + 30)
                    low_v = max(20, v_peak_idx - 40)
                    high_v = min(255, v_peak_idx + 40)

                    red_ranges.append(((low_h, low_s, low_v), (high_h, high_s, high_v)))

            adaptive_ranges['red'] = red_ranges if red_ranges else base_ranges['red']

            # 绿色颜色检测
            green_mask = ((hsv[:,:,0] >= 35) & (hsv[:,:,0] <= 85)).astype(np.uint8) * 255
            if np.sum(green_mask) > 1000:  # 足够的绿色像素
                green_pixels = hsv[green_mask > 0]
                if len(green_pixels) > 0:
                    h_mean, h_std = np.mean(green_pixels[:, 0]), np.std(green_pixels[:, 0])
                    s_mean, s_std = np.mean(green_pixels[:, 1]), np.std(green_pixels[:, 1])
                    v_mean, v_std = np.mean(green_pixels[:, 2]), np.std(green_pixels[:, 2])

                    adaptive_ranges['green'] = [(
                        (max(20, int(h_mean - 2*h_std)), max(20, int(s_mean - 2*s_std)), max(20, int(v_mean - 2*v_std))),
                        (min(140, int(h_mean + 2*h_std)), min(255, int(s_mean + 2*s_std)), min(255, int(v_mean + 2*v_std)))
                    )]
                else:
                    adaptive_ranges['green'] = base_ranges['green']
            else:
                adaptive_ranges['green'] = base_ranges['green']

            # 蓝色颜色检测
            blue_mask = ((hsv[:,:,0] >= 90) & (hsv[:,:,0] <= 130)).astype(np.uint8) * 255
            if np.sum(blue_mask) > 1000:  # 足够的蓝色像素
                blue_pixels = hsv[blue_mask > 0]
                if len(blue_pixels) > 0:
                    h_mean, h_std = np.mean(blue_pixels[:, 0]), np.std(blue_pixels[:, 0])
                    s_mean, s_std = np.mean(blue_pixels[:, 1]), np.std(blue_pixels[:, 1])
                    v_mean, v_std = np.mean(blue_pixels[:, 2]), np.std(blue_pixels[:, 2])

                    adaptive_ranges['blue'] = [(
                        (max(70, int(h_mean - 2*h_std)), max(30, int(s_mean - 2*s_std)), max(20, int(v_mean - 2*v_std))),
                        (min(150, int(h_mean + 2*h_std)), min(255, int(s_mean + 2*s_std)), min(255, int(v_mean + 2*v_std)))
                    )]
                else:
                    adaptive_ranges['blue'] = base_ranges['blue']
            else:
                adaptive_ranges['blue'] = base_ranges['blue']

            return adaptive_ranges

        except Exception as e:
            rospy.logdebug("Adaptive color range failed, using base ranges: %s", e)
            return base_ranges

    def _find_histogram_peaks(self, hist, threshold=0.1):
        """
        Find peaks in histogram above threshold
        """
        peaks = []
        max_val = np.max(hist)
        threshold_val = max_val * threshold

        for i in range(1, len(hist) - 1):
            if hist[i] > threshold_val and hist[i] > hist[i-1] and hist[i] > hist[i+1]:
                peaks.append(i)

        return peaks

    def _sample_depth_enhanced(self, cx, cy, img_width, img_height):
        """
        Enhanced depth sampling with multiple filtering and validation methods.
        """
        if self.last_depth_image is None:
            return None if self.last_depth_scalar is None else int(self.last_depth_scalar)

        try:
            w_meta, h_meta, _ = self.last_depth_image_meta

            # 坐标变换
            if w_meta == img_width and h_meta == img_height:
                dx, dy = cx, cy
            else:
                # 缩放坐标
                sx = float(w_meta) / float(img_width)
                sy = float(h_meta) / float(img_height)
                dx = int(cx * sx)
                dy = int(cy * sy)

            # 确保坐标在边界内
            dx = max(0, min(w_meta-1, dx))
            dy = max(0, min(h_meta-1, dy))

            # 方法1：直接采样
            direct_depth = self.last_depth_image[dy, dx]

            # 方法2：邻域中值滤波（3x3内核）
            kernel_size = 3
            half_kernel = kernel_size // 2
            neighborhood = []
            for i in range(max(0, dy - half_kernel), min(h_meta, dy + half_kernel + 1)):
                for j in range(max(0, dx - half_kernel), min(w_meta, dx + half_kernel + 1)):
                    val = self.last_depth_image[i, j]
                    if val > 0 and val < 10000:  # 过滤掉无效深度
                        neighborhood.append(val)

            median_depth = np.median(neighborhood) if neighborhood else direct_depth

            # 方法3：双边滤波用于边缘保持
            try:
                # 应用双边滤波以减少噪声同时保持边缘
                filtered_depth = cv2.bilateralFilter(self.last_depth_image.astype(np.float32), 5, 50, 50)
                bilateral_depth = filtered_depth[dy, dx]
            except:
                bilateral_depth = median_depth

            # 选择最佳深度估计
            depths = [d for d in [direct_depth, median_depth, bilateral_depth] if d > 0 and d < 10000]
            if depths:
                # 使用有效深度估计的中值以提高鲁棒性
                final_depth = np.median(depths)
            else:
                final_depth = direct_depth

            # 验证：检查深度是否合理（在100mm到5000mm之间）
            if final_depth < 100 or final_depth > 5000:
                return None

            return int(final_depth)

        except Exception as e:
            rospy.logdebug("Enhanced depth sampling failed: %s", e)
            return None if self.last_depth_scalar is None else int(self.last_depth_scalar)

def main():
    ColorDetectionCV()
    rospy.spin()

if __name__ == '__main__':
    main()
