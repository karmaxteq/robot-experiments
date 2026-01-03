#!/usr/bin/env python3
import os, sys, time, subprocess, math, random, json

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

def write_ply(points, colors, outpath):
    n = len(points)
    with open(outpath, 'w') as fh:
        fh.write("ply\nformat ascii 1.0\n")
        fh.write(f"element vertex {n}\n")
        fh.write("property float x\nproperty float y\nproperty float z\n")
        fh.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        fh.write("end_header\n")
        for (x,y,z), (r,g,b) in zip(points, colors):
            fh.write(f"{x:.4f} {y:.4f} {z:.4f} {int(r)} {int(g)} {int(b)}\n")

def write_pcd_ascii(points, outpath):
    n = len(points)
    with open(outpath, 'w') as fh:
        fh.write("# .PCD v0.7 - Point Cloud Data file format\n")
        fh.write("VERSION 0.7\n")
        fh.write("FIELDS x y z\n")
        fh.write("SIZE 4 4 4\n")
        fh.write("TYPE F F F\n")
        fh.write("COUNT 1 1 1\n")
        fh.write(f"WIDTH {n}\n")
        fh.write("HEIGHT 1\n")
        fh.write("VIEWPOINT 0 0 0 1 0 0 0\n")
        fh.write(f"POINTS {n}\n")
        fh.write("DATA ascii\n")
        for (x,y,z) in points:
            fh.write(f"{x:.4f} {y:.4f} {z:.4f}\n")

def generate_sparse_map(num_points=3000, spread=8.0, height=2.0):
    pts = []
    cols = []
    random.seed(2026)
    for i in range(num_points):
        ang = random.random() * 2.0 * math.pi
        r = spread * (0.1 + 0.9 * random.random())
        x = r * math.cos(ang)
        y = r * math.sin(ang)
        z = random.uniform(-0.2, height)
        pts.append((x, y, z))
        c = int(120 + 120 * (z / height))
        cols.append((c, 255 - c, (c*7)%255))
    return pts, cols

def run_mock_orb_demo():
    rospy.loginfo("Mock ORB_SLAM2 demo: generate keyframes and sparse map")
    outdir = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'orb_mock')
    os.makedirs(outdir, exist_ok=True)
    # 生成关键帧
    keyframes = []
    for i in range(0, 200, 5):
        ang = math.radians(i)
        keyframes.append({'id': i//5, 'timestamp': time.time() + i*0.01, 'pose': [math.cos(ang)*1.5, math.sin(ang)*1.5, 0.0, i]})
    kfpath = os.path.join(outdir, 'keyframes.json')
    with open(kfpath, 'w') as fh:
        json.dump({'keyframes': keyframes}, fh, indent=2)
    # 生成稀疏地图（ply + pcd）
    pts, cols = generate_sparse_map(num_points=4000, spread=6.0, height=2.5)
    ply_path = os.path.join(outdir, 'sparse_map_mock.ply')
    write_ply(pts, cols, ply_path)
    pcd_path = os.path.join(outdir, 'sparse_map_mock.pcd')
    write_pcd_ascii(pts, pcd_path)
    # 创建运行日志
    runlog = {'timestamp': time.time(), 'num_keyframes': len(keyframes), 'num_points': len(pts)}
    with open(os.path.join(outdir, 'runlog.json'), 'w') as fh:
        json.dump(runlog, fh, indent=2)
    rospy.loginfo("Wrote mock ORB outputs to %s", outdir)

def run_orb_slam2(orb_exec, dataset_cfg):
    rospy.loginfo("Launching ORB_SLAM2 executable: %s with cfg %s", orb_exec, dataset_cfg)
    try:
        subprocess.check_call([orb_exec, dataset_cfg])
    except Exception as e:
        rospy.loginfo("Failed to run ORB_SLAM2: %s", e)

def main():
    rospy.init_node('run_orb_slam2_demo')
    mode = rospy.get_param('~mode', 'mock')
    rospy.loginfo("Starting ORB_SLAM2 demo (mode=%s)", mode)
    if mode == 'mock':
        run_mock_orb_demo()
    else:
        orb_exec = rospy.get_param('~orb_exec', '/usr/local/bin/ORB_SLAM2')
        cfg = rospy.get_param('~cfg', '')
        run_orb_slam2(orb_exec, cfg)

if __name__ == '__main__':
    main()


