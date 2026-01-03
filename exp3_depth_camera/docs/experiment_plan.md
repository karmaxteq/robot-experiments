实验三 - 详细实验设计与执行计划

概述
本文件为实验三（深度相机）提供分步实验设计、预期输入/输出、评估指标以及在 mock 与真实 ROS 环境下的运行指南。目标是覆盖：相机使用、标定、颜色/物体检测、视觉循迹自动驾驶、2D 建图与导航、RTAB-Map、ORB_SLAM2 与 OctoMap。

1) 相机使用与准备
- 目标：说明如何采集帧、格式（RGB + 深度）、帧率与分辨率建议、相机坐标系约定。
- 输入：RGB 图像（uint8），深度图（uint16，单位 mm）。
- 输出：标准化图像（numpy array），camera_info（fx, fy, cx, cy）与畸变参数。

2) 相机标定（Depth + RGB）
- 方法：使用棋盘格 OpenCV 标定流程（见 `nodes/depth_camera_calib.py`）。
- 步骤：
  - 采集多视角棋盘图像（建议 15+ 张）。
  - 运行标定脚本，导出 camera_matrix、dist_coefs、以及 YAML。
  - 验证：重投影误差 < 0.5 像素为理想目标。

3) 颜色检测与可视化
- 目标：稳定检测特定颜色块并输出 bbox/centroid/深度。
- 方法：
  - HSV 范围阈值 + 形态学清理 + 轮廓筛选（已在 `nodes/color_detection_cv.py` 实现）。
  - 可视化：在图像上绘制 bbox/centroid/depth 并保存到 `outputs/frames/`。

4) 物体检测与跟踪
- 目标：基于检测结果进行多帧关联与跟踪（建议使用 OpenCV 的 CSRT/KCF 或者 SORT）。
- 输出：每帧的跟踪 ID、bbox、质心与深度。
- 评估：ID 连贯性、跟踪丢失次数、跟踪精度（IoU）。

5) 视觉循迹自动驾驶（跟随行为）
- 目标：机器人基于相机检测到的目标实现跟随（保留距离与朝向）。
- 控制器：
  - 横向（角速度）由目标在图像中的偏移决定（像素 -> 角度 -> deg/s）。
  - 纵向（线速度）由深度误差决定（PID 控制，mm -> mm/s）。
- 输出：导航命令流 `/navigation/cmd`（JSON）。

6) 2D 建图（gmapping）与导航
- 目标：在室内环境中构建 2D 占据栅格地图并使用 move_base 导航。
- ROS 命令示例（真实环境）：
  - `roslaunch gmapping slam_gmapping.launch`
  - `rosrun map_server map_saver -f my_map`
- Mock：提供脚本 `scripts/run_gmapping_demo.py` 展示如何在 mock 下进行数据流仿真并记录伪地图文件。

7) RTAB-Map 集成（RGB-D 在线建图）
- 目标：使用 RTAB-Map 进行稠密/半稠密建图并导出点云/网格。
- 要点：
  - 启动 `rtabmap.launch` 并将 `rgbd_camera` 或 `depth/image_raw` 作为输入。
  - 保存结果到 `.db` 并导出 `point_cloud`。

8) ORB_SLAM2 基础与数据导出
- 目标：演示 ORB_SLAM2 的离线回放与关键帧/稀疏点云导出。
- 步骤：使用 dataset（TUM/EuRoC）或实时相机输入，运行 ORB_SLAM2，保存 KeyFrame/MapPoints。

9) ORB_SLAM2 -> OctoMap 工作流
- 概述：
  - 从 ORB_SLAM2 导出的稀疏点云（或通过深度图重建的稠密点云）生成 PCD 文件。
  - 使用 PCL/OctoMap 将 PCD 转换为 OctoMap（占据体素地图）。
- 输出：OctoMap `.ot` 文件，可用于 3D 路径规划或体素避障。

实验记录与评估
- 每个实验需记录：输入（图像/rosbag）、算法输出（JSON、PCD、地图）、日志与参数文件。
- 建议使用 `outputs/` 目录分层保存每次实验产物，并生成 `report.json` 汇总指标。

附：常见问题与注意事项
- 在真实设备上运行前，请确认深度相机的深度度量单位（mm 或 m）并统一处理；采集样本时避免光照骤变。


