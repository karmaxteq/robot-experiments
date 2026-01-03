#!/usr/bin/env python3
import os, sys, time, subprocess, random, math, json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

def write_ply(points, colors, outpath):
    """
    Write ASCII PLY file with points Nx3 and colors Nx3 (0-255)
    """
    n = len(points)
    with open(outpath, 'w') as fh:
        fh.write("ply\nformat ascii 1.0\n")
        fh.write(f"element vertex {n}\n")
        fh.write("property float x\nproperty float y\nproperty float z\n")
        fh.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        fh.write("end_header\n")
        for (x,y,z), (r,g,b) in zip(points, colors):
            fh.write(f"{x:.4f} {y:.4f} {z:.4f} {int(r)} {int(g)} {int(b)}\n")

def generate_mock_point_cloud(num_points=5000, radius=5.0, height=2.0):
    pts = []
    cols = []
    random.seed(42)
    for i in range(num_points):
        # 在原点周围的圆柱壳中采样
        ang = random.random() * 2.0 * math.pi
        r = radius * (0.2 + 0.8 * random.random())
        x = r * math.cos(ang)
        y = r * math.sin(ang)
        z = random.uniform(-0.2, height)
        # 按z值渐变着色
        cval = int(100 + 155 * (z / height))
        pts.append((x, y, z))
        cols.append((cval, 255 - cval, int((cval*3)%255)))
    return pts, cols

def run_mock_rtabmap_demo():
    rospy.loginfo("Mock RTAB-Map demo: simulate database creation and point cloud export")
    outdir = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'rtabmap_mock')
    os.makedirs(outdir, exist_ok=True)
    # 创建一个简单的占位符数据库文件
    dbpath = os.path.join(outdir, 'rtabmap_mock.db')
    meta = {'created': time.time(), 'tool': 'mock_rtabmap', 'version': '0.1'}
    with open(dbpath, 'w') as fh:
        fh.write(json.dumps(meta))
    rospy.loginfo("Wrote mock RTAB-Map DB to %s", dbpath)

    # 生成并保存点云PLY
    pts, cols = generate_mock_point_cloud(num_points=8000, radius=6.0, height=2.5)
    ply_path = os.path.join(outdir, 'point_cloud_mock.ply')
    write_ply(pts, cols, ply_path)
    rospy.loginfo("Wrote mock point cloud to %s (%d points)", ply_path, len(pts))

    # 也写入一个小姿势图（关键帧）占位符
    keyframes = []
    for i in range(0, 360, 10):
        ang = math.radians(i)
        keyframes.append({'id': i//10, 'pose': [math.cos(ang)*2.0, math.sin(ang)*2.0, 0.0, i]})
    with open(os.path.join(outdir, 'keyframes.json'), 'w') as fh:
        json.dump({'keyframes': keyframes}, fh, indent=2)
    rospy.loginfo("Wrote mock keyframes to %s", os.path.join(outdir, 'keyframes.json'))

    # 写入带有参数的运行日志
    runlog = {'timestamp': time.time(), 'num_points': len(pts), 'db': os.path.basename(dbpath), 'ply': os.path.basename(ply_path)}
    with open(os.path.join(outdir, 'runlog.json'), 'w') as fh:
        json.dump(runlog, fh, indent=2)
    rospy.loginfo("RTAB-Map mock outputs written to %s", outdir)

def run_ros_rtabmap():
    rospy.loginfo("Attempting to launch rtabmap via roslaunch")
    try:
        subprocess.check_call(['roslaunch', 'rtabmap_ros', 'rtabmap.launch'])
    except Exception as e:
        rospy.loginfo("Failed to launch rtabmap via roslaunch: %s", e)

def main():
    rospy.init_node('run_rtabmap_demo')
    mode = rospy.get_param('~mode', 'mock')
    rospy.loginfo("Starting RTAB-Map demo (mode=%s)", mode)
    if mode == 'mock':
        run_mock_rtabmap_demo()
    else:
        run_ros_rtabmap()

if __name__ == '__main__':
    main()


