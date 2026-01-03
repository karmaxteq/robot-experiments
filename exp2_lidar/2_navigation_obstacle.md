# 实验二 - 部分 2：导航避障

## 目标
- 基于激光雷达数据实现局部避障决策，并结合 gmapping 地图实现简单导航（点到点）功能的 mock 演示。

## 算法概述
- 避障模块订阅 ` /scan`，将近距离在阈值内的点视为障碍物，产生避让动作（例如旋转或后退）。
- 导航模块接收目标位姿（x,y），结合当前里程计/位置（mock 提供）与地图信息，规划简单路径（基于向量/角度）并发布 `/cmd_vel`。
- 在 mock 环境中，我们使用阈值检测和向量朝向策略来模拟避障与轨迹修正。

## 接口
- 订阅：`/scan`（LaserScan）
- 订阅：`/goal`（自定义简单目标 {x,y}）
- 发布：`/cmd_vel`（geometry_msgs/Twist）
- 日志/可视化：控制台输出决策过程

## 文件说明
- `nodes/obstacle_avoidance_node.py`：实现激光阈值检测、避障状态机并发布 `/cmd_vel` 模拟动作。
- `nodes/navigation_demo.py`：组合 gmapping 地图与避障模块，接收目标并驱动机器人向目标移动（在 mock 中打印状态和发布 `/cmd_vel`）。
- `scripts/run_navigation_demo.py`：启动 demo，发布一系列模拟激光帧与目标点以测试导航与避障逻辑。

## 测试
- 运行：`python3 scripts/run_navigation_demo.py`，观察终端日志，验证机器人在无障碍情况下向目标前进，遇到近障碍会转向或后退避障，随后继续前往目标。


