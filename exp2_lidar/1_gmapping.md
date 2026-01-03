# 实验二 - 部分 1：gmapping 建图算法

## 目标
- 基于激光雷达数据（/scan），使用 gmapping 算法构建二维栅格地图，并将地图保存为图片或 ROS 地图文件（map.yaml / map.pgm）。
- 在无 ROS 环境下提供 mock 演示，展示激光数据到栅格地图更新的逻辑和接口。

## 所需硬件/依赖
- 激光雷达（例如 RPLIDAR、Hokuyo）
- ROS（真实环境中需要 `gmapping` 包）
- 在本仓库提供的 mock 环境下，不依赖外部 ROS 包。

## 算法概述
- 接收 `/scan`（LaserScan）消息，维护一个局部栅格地图（2D numpy array）并通过坐标变换（里程计/tf）将激光点投影到地图坐标。
- 使用粒子滤波（GMapping 实际实现较复杂），在 mock 环境中我们使用简化策略：将每次激光点云直接投影到栅格并标记为障碍物或空闲。
- 周期性导出地图（例如每 5 秒）为图像进行可视化。

## 接口设计（mock）
- 订阅：`/scan`（`sensor_msgs/LaserScan`，mock 简化类型）
- 发布：`/map_update`（自定义消息或直接写入文件并发布日志）
- 服务：`/save_map`（保存当前地图到磁盘）

## 文件说明
- `nodes/gmapping_demo.py`：接收 mock 激光数据，更新内部栅格，并在终端打印/保存地图快照。
- `scripts/run_gmapping_demo.py`：启动节点并发布合成的激光数据以触发建图流程。

## 测试（mock）
1. 运行 `python3 scripts/run_gmapping_demo.py`（会使用仓库内的 mock rospy/sensor_msgs）。
2. 程序会在控制台输出建图进度并在 `experiments/exp2_lidar/logs/` 下保存 `map_snapshot_N.npy`（栅格数组）或 `map_snapshot_N.png`（如安装 PIL）。

## 真实部署提示
- 在真实 ROS 环境中，请使用 `slam_gmapping` 或 `gmapping` 节点，配置激光与里程计的 tf，运行：  
  - `rosrun gmapping slam_gmapping scan:=/scan`  
  - 使用 `map_server` 保存地图：`rosrun map_server map_saver -f map_name`。


