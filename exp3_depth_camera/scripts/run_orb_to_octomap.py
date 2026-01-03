#!/usr/bin/env python3
"""
Convert ORB_SLAM2 exported sparse points / keyframes into an OctoMap-like occupancy representation.
This script supports ASCII PLY and ASCII PCD inputs (as produced by the mock ORB demo), performs a voxel-grid
quantization to detect occupied voxels, and writes:
 - a mock OctoMap text `.ot` file listing voxel centers,
 - a PLY file with voxel center points for visualization,
 - a JSON summary.
If `octomap_server` (or another system tool) is available, the script will attempt to call it; otherwise it
writes mock outputs to the outputs directory.
"""
import os, sys, math, json, argparse, subprocess

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
OUTDIR = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'octomap')
os.makedirs(OUTDIR, exist_ok=True)

def read_ply_ascii(path):
    pts = []
    with open(path, 'r') as fh:
        header_ended = False
        for line in fh:
            if not header_ended:
                if line.strip() == 'end_header':
                    header_ended = True
                continue
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            # 前3个值应该是x y z
            try:
                x = float(parts[0]); y = float(parts[1]); z = float(parts[2])
                pts.append((x, y, z))
            except Exception:
                continue
    return pts

def read_pcd_ascii(path):
    pts = []
    with open(path, 'r') as fh:
        header_ended = False
        for line in fh:
            if not header_ended:
                if line.strip().lower().startswith('data ascii'):
                    header_ended = True
                continue
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            try:
                x = float(parts[0]); y = float(parts[1]); z = float(parts[2])
                pts.append((x, y, z))
            except Exception:
                continue
    return pts

def voxelize_points(points, voxel_size):
    """
    Quantize points into voxel grid. Returns dict voxel_index -> count and dict index->center.
    voxel_index is a tuple of ints (ix,iy,iz).
    """
    vox = {}
    centers = {}
    for (x,y,z) in points:
        ix = int(math.floor(x / voxel_size))
        iy = int(math.floor(y / voxel_size))
        iz = int(math.floor(z / voxel_size))
        key = (ix, iy, iz)
        vox[key] = vox.get(key, 0) + 1
    for k, cnt in vox.items():
        centers[k] = ((k[0] + 0.5) * voxel_size, (k[1] + 0.5) * voxel_size, (k[2] + 0.5) * voxel_size)
    return vox, centers

def write_octomap_mock(centers, outpath):
    """
    Write a simple text representation listing voxel centers.
    """
    with open(outpath, 'w') as fh:
        fh.write("# 模拟OctoMap表示：体素中心列表\n")
        fh.write("voxel_count: %d\n" % len(centers))
        for k, c in centers.items():
            fh.write("%d %d %d -> %.4f %.4f %.4f\n" % (k[0], k[1], k[2], c[0], c[1], c[2]))

def write_ply_points(points, outpath):
    n = len(points)
    with open(outpath, 'w') as fh:
        fh.write("ply\nformat ascii 1.0\n")
        fh.write(f"element vertex {n}\n")
        fh.write("property float x\nproperty float y\nproperty float z\n")
        fh.write("end_header\n")
        for x,y,z in points:
            fh.write(f"{x:.4f} {y:.4f} {z:.4f}\n")

def try_system_octomap_conversion(src_pcd, out_ot):
    """
    Attempt to call system octomap conversion tools if available.
    This is a best-effort; many systems won't have these installed.
    """
    try:
        # 示例：octomap_server可以订阅点云话题；这里我们尝试占位符命令
        subprocess.check_call(['octomap_server', src_pcd, '-o', out_ot])
        return True
    except Exception:
        return False

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--src', help='source pcd/ply file exported by ORB_SLAM2', required=False, default='')
    p.add_argument('--voxel', type=float, default=0.2, help='voxel size in meters')
    p.add_argument('--outdir', default=OUTDIR, help='output directory')
    args = p.parse_args()
    src = args.src
    voxel = float(args.voxel)
    outdir = args.outdir
    os.makedirs(outdir, exist_ok=True)

    candidates = []
    if not src:
        # 尝试常见的模拟输出位置
        cand1 = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'orb_mock', 'sparse_map_mock.ply')
        cand2 = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'orb_mock', 'sparse_map_mock.pcd')
        candidates = [cand1, cand2]
    else:
        candidates = [src]

    src_path = None
    for c in candidates:
        if c and os.path.exists(c):
            src_path = c
            break
    if not src_path:
        print("No source point cloud found; will write an empty mock octomap placeholder")
        write_octomap_mock({}, os.path.join(outdir, 'octomap_mock.ot'))
        return

    pts = []
    lower = src_path.lower()
    if lower.endswith('.ply'):
        pts = read_ply_ascii(src_path)
    elif lower.endswith('.pcd'):
        pts = read_pcd_ascii(src_path)
    else:
        # 尝试两个读取器
        try:
            pts = read_ply_ascii(src_path)
        except Exception:
            try:
                pts = read_pcd_ascii(src_path)
            except Exception:
                pts = []

    if not pts:
        print("No points parsed from source; writing mock placeholder")
        write_octomap_mock({}, os.path.join(outdir, 'octomap_mock.ot'))
        return

    vox, centers = voxelize_points(pts, voxel)
    # 写入octomap模拟表示
    out_ot = os.path.join(outdir, 'octomap_mock.ot')
    write_octomap_mock(centers, out_ot)

    # 将体素中心写入PLY以供可视化
    center_points = list(centers.values())
    ply_out = os.path.join(outdir, 'octomap_voxels.ply')
    write_ply_points(center_points, ply_out)

    # 写入摘要JSON
    summary = {'src': src_path, 'num_points': len(pts), 'voxel_size': voxel, 'num_voxels': len(centers)}
    with open(os.path.join(outdir, 'octomap_summary.json'), 'w') as fh:
        json.dump(summary, fh, indent=2)

    # 如果可用，尝试系统octomap转换（尽力而为）
    success = False
    try:
        success = try_system_octomap_conversion(src_path, os.path.join(outdir, 'octomap_system.ot'))
    except Exception:
        success = False
    if not success:
        print("System octomap conversion not available or failed; wrote mock octomap to", out_ot)
    else:
        print("System octomap conversion succeeded; see octomap_system.ot")

if __name__ == '__main__':
    main()


