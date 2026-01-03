import numpy as np
from experiments.exp2_lidar.nodes.rrt_explorer import RRTExplorer

def test_rrt_planner_on_empty_grid(tmp_path):
    # 创建一个假的空地图 npy
    logs = tmp_path / "logs"
    logs.mkdir()
    arr = np.zeros((100, 100), dtype=np.uint8)
    npy = logs / "map_snapshot_1.npy"
    np.save(str(npy), arr)
    # 将工作目录指向项目和日志
    import os
    cwd = os.getcwd()
    try:
        os.environ['PWD'] = str(tmp_path)
        # 实例化规划器并加载地图
        p = RRTExplorer()
        # 猴子补丁内部路径
        p.last_map_mtime = 0
        p._load_map_if_needed()
        # 规划到可到达的目标
        p.goal = (1.0, 0.0)
        p._plan_and_publish()
        # 规划后，期望在 plans 目录中有一些规划文件（可能已创建）
        # 我们无法在此断言在模拟的 rospy 总线上的发布，只需确保没有异常
        assert p.grid is not None
    finally:
        os.chdir(cwd)


