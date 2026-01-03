#!/usr/bin/env python3
import os, sys, time, subprocess, math, json, random

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy

def generate_mock_map(width=200, height=200, resolution=0.05):
    """
    Generate a pseudo-occupancy grid with walls and obstacles and a simulated robot trajectory.
    Returns (map_array, trajectory)
    map_array: 2D list of values 0..255 (0 occupied, 254 free, 205 unknown)
    """
    # 初始化未知
    UNKNOWN = 205
    OCC = 0
    FREE = 254
    grid = [[UNKNOWN for _ in range(width)] for _ in range(height)]

    # 绘制外墙
    for x in range(width):
        grid[0][x] = OCC
        grid[height-1][x] = OCC
    for y in range(height):
        grid[y][0] = OCC
        grid[y][width-1] = OCC

    # 散布障碍物（矩形）
    random.seed(1234)
    for i in range(20):
        w = random.randint(4, 20)
        h = random.randint(4, 20)
        x = random.randint(2, width - w - 2)
        y = random.randint(2, height - h - 2)
        for yy in range(y, y+h):
            for xx in range(x, x+w):
                grid[yy][xx] = OCC

    # 创建自由空间掩码和简单轨迹（一个循环）
    traj = []
    cx = width // 2
    cy = height // 2
    radius = min(width, height) // 3
    for t in range(0, 360, 8):
        ang = math.radians(t)
        rx = int(cx + radius * math.cos(ang))
        ry = int(cy + radius * math.sin(ang))
        traj.append({'x': rx, 'y': ry, 'theta': t})
        # 将轨迹周围的走廊标记为自由
        for dy in range(-3, 4):
            for dx in range(-6, 7):
                xx = rx + dx
                yy = ry + dy
                if 0 <= xx < width and 0 <= yy < height and grid[yy][xx] != OCC:
                    grid[yy][xx] = FREE

    # 以一定概率将剩余未知区域填充为自由
    for y in range(height):
        for x in range(width):
            if grid[y][x] == UNKNOWN:
                grid[y][x] = FREE if random.random() > 0.15 else UNKNOWN

    return grid, traj, resolution

def save_pgm_and_yaml(grid, resolution, outdir, mapname='map'):
    """
    Save grid as PGM (P2) and YAML metadata compatible with ROS map_server.
    """
    height = len(grid)
    width = len(grid[0]) if height else 0
    pgm_path = os.path.join(outdir, f'{mapname}.pgm')
    yaml_path = os.path.join(outdir, f'{mapname}.yaml')
    # 转换为PGM值：使用0=占用，254=自由，205=未知
    maxval = 255
    with open(pgm_path, 'w') as fh:
        fh.write("P2\n")
        fh.write(f"# 模拟gmapping生成的地图\n")
        fh.write(f"{width} {height}\n")
        fh.write(f"{maxval}\n")
        for y in range(height):
            row = ' '.join(str(int(grid[y][x])) for x in range(width))
            fh.write(row + "\n")
    # YAML
    metadata = {
        'image': os.path.basename(pgm_path),
        'resolution': float(resolution),
        'origin': [ - (width * resolution) / 2.0, - (height * resolution) / 2.0, 0.0 ],
        'negate': 0,
        'occupied_thresh': 0.65,
        'free_thresh': 0.196
    }
    with open(yaml_path, 'w') as fh:
        for k, v in metadata.items():
            fh.write(f"{k}: {v}\n")
    return pgm_path, yaml_path

def run_mock_gmapping_demo():
    rospy.loginfo("Mock gmapping demo: generating pseudo-map and trajectory")
    outdir = os.path.join(PROJECT_ROOT, 'experiments', 'exp3_depth_camera', 'outputs', 'gmapping_mock')
    os.makedirs(outdir, exist_ok=True)
    grid, traj, resolution = generate_mock_map(width=300, height=300, resolution=0.05)
    pgm, yml = save_pgm_and_yaml(grid, resolution, outdir, mapname='mock_map')
    # 保存轨迹和小的扫描日志
    with open(os.path.join(outdir, 'trajectory.json'), 'w') as fh:
        json.dump(traj, fh, indent=2)
    scans = [{'step': i, 'pose': t, 'ranges': [random.randint(200, 2000) for _ in range(360)]} for i, t in enumerate(traj)]
    with open(os.path.join(outdir, 'scans.json'), 'w') as fh:
        json.dump(scans, fh)
    rospy.loginfo("Wrote mock map to %s and metadata %s", pgm, yml)

def run_ros_gmapping():
    rospy.loginfo("Attempting to launch gmapping via roslaunch")
    try:
        subprocess.check_call(['roslaunch', 'gmapping', 'slam_gmapping.launch'])
    except Exception as e:
        rospy.loginfo("Failed to launch gmapping via roslaunch: %s", e)

def main():
    rospy.init_node('run_gmapping_demo')
    mode = rospy.get_param('~mode', 'mock')  # 'mock' or 'ros'
    rospy.loginfo("Starting gmapping demo (mode=%s)", mode)
    if mode == 'mock':
        run_mock_gmapping_demo()
    else:
        run_ros_gmapping()

if __name__ == '__main__':
    main()


