import math
import numpy as np

def test_scan_to_points_simple():
    from experiments.exp2_lidar.nodes.gmapping_demo import scan_to_points

    class LS:
        def __init__(self, ranges, angle_min, angle_increment):
            self.ranges = ranges
            self.angle_min = angle_min
            self.angle_increment = angle_increment

    ranges = [1.0] * 360
    scan = LS(ranges=ranges, angle_min=0.0, angle_increment=2 * math.pi / 360)
    pts = scan_to_points(scan)
    assert len(pts) == 360


def test_world_grid_roundtrip():
    from experiments.exp2_lidar.nodes.global_planner import world_to_grid, grid_to_world
    g = np.zeros((100, 100), dtype=np.uint8)
    gx, gy = world_to_grid(0.5, -0.2, g)
    x, y = grid_to_world(gx, gy, g)
    assert isinstance(x, float) and isinstance(y, float)
    # 往返应该接近原始值（在一个单元格内）
    assert abs(x - 0.5) < 0.06
    assert abs(y - (-0.2)) < 0.06


def test_distance_transform_basic():
    from experiments.exp2_lidar.nodes.dwa_local_planner import DWAPlanner

    # 创建一个小的占用栅格，中心有一个障碍物
    occ = np.zeros((21, 21), dtype=np.uint8)
    occ[10, 10] = 1
    planner = DWAPlanner()
    dt = planner._distance_transform(occ)
    # 障碍物单元格处的距离应该是 0
    assert dt[10, 10] == 0.0
    # 相邻单元格处的距离应该 > 0
    assert dt[10, 11] > 0.0


