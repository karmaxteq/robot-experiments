#!/usr/bin/env python3
import os, sys, time, json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(PROJECT_ROOT, 'experiments', 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import experiments.mock.rospy as rospy
from experiments.mock.std_msgs.msg import String

try:
    import cv2
    import numpy as np
except Exception as e:
    cv2 = None
    np = None
# 如果可用，通过cv_bridge支持ROS Image
try:
    from sensor_msgs.msg import Image as RosImage  # type: ignore
    from cv_bridge import CvBridge  # type: ignore
    _HAS_CV_BRIDGE = True
except Exception:
    RosImage = None
    CvBridge = None
    _HAS_CV_BRIDGE = False

def calibrate_from_folder(image_folder, board_size=(9,6), square_size=1.0, pattern_images_limit=None):
    """
    Perform full camera calibration using images in image_folder.
    Returns camera_matrix (3x3) and dist_coefs (k1,k2,p1,p2,k3).
    """
    if cv2 is None or np is None:
        raise RuntimeError("OpenCV and numpy are required for calibration")

    # 准备对象点，如(0,0,0), (1,0,0)...按square_size缩放
    objp = np.zeros((board_size[0]*board_size[1], 3), np.float32)
    objp[:,:2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1,2)
    objp *= float(square_size)

    objpoints = []  # 3d points in real world space
    imgpoints = []  # 2d points in image plane.
    images = sorted([os.path.join(image_folder, f) for f in os.listdir(image_folder)
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
    if pattern_images_limit:
        images = images[:pattern_images_limit]

    img_shape = None
    for fname in images:
        img = cv2.imread(fname)
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        img_shape = gray.shape[::-1]
        # 查找棋盘角点
        ret, corners = cv2.findChessboardCorners(gray, board_size, None)
        if not ret:
            # 在较难的图像上尝试自适应阈值和cornerSubPix
            ret, corners = cv2.findChessboardCorners(gray, board_size,
                                                     cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
        if ret:
            # 精化角点
            term = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners2 = cv2.cornerSubPix(gray, corners, (11,11), (-1,-1), term)
            objpoints.append(objp)
            imgpoints.append(corners2)
        # 继续扫描图像

    if not objpoints or not imgpoints:
        raise RuntimeError("No valid calibration patterns found in folder: %s" % image_folder)

    # 标定相机
    ret, camera_matrix, dist_coefs, rvecs, tvecs = cv2.calibrateCamera(objpoints, imgpoints, img_shape, None, None)
    if not ret:
        raise RuntimeError("Calibration failed")
    # 转换为普通列表以便序列化
    cam = camera_matrix.tolist()
    dist = dist_coefs.flatten().tolist()
    return cam, dist

def calibrate_from_images(image_list, board_size=(9,6), square_size=1.0):
    """
    Calibrate from a list of RGB/BGR numpy arrays.
    """
    if cv2 is None or np is None:
        raise RuntimeError("OpenCV and numpy are required for calibration")
    objp = np.zeros((board_size[0]*board_size[1], 3), np.float32)
    objp[:,:2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1,2)
    objp *= float(square_size)
    objpoints = []
    imgpoints = []
    img_shape = None
    for img in image_list:
        if img is None:
            continue
        # 期望BGR图像
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        except Exception:
            try:
                gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
            except Exception:
                continue
        img_shape = gray.shape[::-1]
        ret, corners = cv2.findChessboardCorners(gray, board_size, None)
        if not ret:
            ret, corners = cv2.findChessboardCorners(gray, board_size,
                                                     cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
        if ret:
            term = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners2 = cv2.cornerSubPix(gray, corners, (11,11), (-1,-1), term)
            objpoints.append(objp)
            imgpoints.append(corners2)
    if not objpoints or not imgpoints:
        raise RuntimeError("No valid calibration patterns found in provided images")
    ret, camera_matrix, dist_coefs, rvecs, tvecs = cv2.calibrateCamera(objpoints, imgpoints, img_shape, None, None)
    if not ret:
        raise RuntimeError("Calibration failed")
    cam = camera_matrix.tolist()
    dist = dist_coefs.flatten().tolist()
    return cam, dist

def main():
    rospy.init_node('depth_camera_calib')
    folder = rospy.get_param('~calib_image_folder', os.path.join(HERE, 'test_images', 'calib'))
    board_w = int(rospy.get_param('~board_width', 9))
    board_h = int(rospy.get_param('~board_height', 6))
    square = float(rospy.get_param('~square_size', 1.0))
    use_topic = bool(rospy.get_param('~use_topic', False))
    max_images = int(rospy.get_param('~max_images', 30))
    timeout = float(rospy.get_param('~timeout', 10.0))
    rospy.loginfo("Starting depth camera calibration using images in %s", folder)
    pub = rospy.Publisher('/depth_camera/calib_result', String, queue_size=1)
    try:
        if use_topic and _HAS_CV_BRIDGE:
            images = []
            bridge = CvBridge()
            collected = {'done': False}

            def _cb(msg):
                try:
                    cv_img = bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
                    images.append(cv_img.copy())
                except Exception:
                    pass
                if len(images) >= max_images:
                    collected['done'] = True

            rospy.Subscriber('/camera/image_raw', RosImage, _cb)
            t0 = time.time()
            rospy.loginfo("Collecting up to %d images from /camera/image_raw (timeout %.1fs)...", max_images, timeout)
            while not collected['done'] and time.time() - t0 < timeout:
                time.sleep(0.1)
            if not images:
                raise RuntimeError("No images collected from topic for calibration")
            cam, dist = calibrate_from_images(images, board_size=(board_w, board_h), square_size=square)
        else:
            cam, dist = calibrate_from_folder(folder, board_size=(board_w, board_h), square_size=square)
        result = {'status':'ok', 'camera_matrix':cam, 'dist_coefs':dist}
        # 保存到yaml以便后续重用
        try:
            import yaml
            outp = os.path.join(folder, 'camera_calib.yaml')
            with open(outp, 'w') as fh:
                yaml.safe_dump(result, fh)
            rospy.loginfo("Saved calibration to %s", outp)
        except Exception:
            rospy.loginfo("Could not save yaml (yaml not installed or write error)")
        pub.publish(String(json.dumps(result)))
        rospy.loginfo("Depth camera calibration done and published")
    except Exception as e:
        rospy.loginfo("Calibration error: %s", e)
        pub.publish(String(json.dumps({'status':'error', 'reason':str(e)})))

if __name__ == '__main__':
    main()


