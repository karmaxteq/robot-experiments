Runbook — 实验三（深度相机）端到端运行手册

概述
本 runbook 汇总如何在 mock（无需 ROS）与真实 ROS 环境下运行实验三的所有子实验：相机标定、图像/深度发布、颜色/物体检测与跟踪、视觉跟随、2D 建图（gmapping）、RTAB-Map、ORB_SLAM2 与 ORB->OctoMap 转换。包括常用参数、输出路径与评估方法。

目录
- 部署与依赖
- 快速一键演示（mock）
- 各模块独立运行命令与参数
- 输出文件说明与目录结构
- 评估指标与建议记录

部署与依赖
- Mock 演示仅依赖 Python（推荐 3.8+）与以下包：numpy, Pillow, (可选) opencv-python, pyyaml。
- 真实 ROS 环境需安装相应包：
  - ROS（Melodic/Noetic 等）
  - gmapping: `ros-<distro>-gmapping`
  - rtabmap_ros: `rtabmap_ros`
  - ORB_SLAM2: 编译并安装 ORB_SLAM2 可执行与配置文件
  - OctoMap / PCL（若做真实 OctoMap 转换）

快速一键演示（mock，无 ROS）
1) 在仓库根目录运行端到端检测/跟踪/跟随演示（会启动检测、跟踪、控制并发布测试图像）：
   python3 experiments/exp3_depth_camera/scripts/run_detection_inprocess.py --save-outputs --delay 0.3
   - `--save-outputs`：启用保存检测与跟踪的可视化到 `experiments/exp3_depth_camera/outputs/`
   - `--delay`：帧间隔（秒）

2) 运行端到端 demo（标定 -> 检测 -> 跟踪 -> 控制）：
   python3 experiments/exp3_depth_camera/scripts/run_end_to_end_demo.py
   - 该脚本会尝试运行 `depth_camera_calib`（一次性）并启动 detector/tracker，然后发布 images。

独立模块运行说明
- 相机标定（使用 OpenCV 棋盘图片）：
  - python3 experiments/exp3_depth_camera/nodes/depth_camera_calib.py _calib_image_folder:=/path/to/images _board_width:=9 _board_height:=6 _square_size:=0.025
  - 输出：会在图片目录下尝试写入 `camera_calib.yaml`，并在 `/depth_camera/calib_result` 发布 JSON（mock uses experiments/mock/rospy bus）。

- 图像与深度发布（从 test_images）：
  - python3 experiments/exp3_depth_camera/nodes/depth_image_publisher.py
  - 发布主题（mock bus）： `/image_raw` (MockImage), `/depth_image` (MockImage encoding '16UC1'), `/depth` (Int16 mean)
  - 可通过脚本 `scripts/run_detection_inprocess.py` 自动驱动发布器

- 颜色检测与可视化：
  - python3 experiments/exp3_depth_camera/nodes/color_detection_cv.py
  - 参数：
    - `~save_outputs` (bool) 启用保存可视化到 `~output_dir`
    - `~output_dir` 指定输出目录
  - 发布：`/depth_camera/detections`（JSON string）格式：
    { "detections": [ {"color":"red","area":...,"bbox":[x,y,w,h],"centroid":[cx,cy],"depth_mm":...}, ... ], "timestamp": ... }

- 物体跟踪（多目标）：
  - python3 experiments/exp3_depth_camera/nodes/object_tracker.py
  - 订阅：`/depth_camera/detections`，发布：`/object_tracker/tracks`（JSON）
  - 参数：`~match_distance_px`, `~max_age_s`, `~save_visual`, `~output_dir`

- 视觉循迹控制（跟随）：
  - python3 experiments/exp3_depth_camera/nodes/visual_follow_controller.py
  - 订阅：`/object_tracker/tracks`
  - 发布：`/navigation/cmd`（JSON: {"linear_mm_s":..., "angular_deg_s":...}）
  - 可配置参数：`~target_id`, `~target_color`, `~desired_distance_mm`, `~kp_depth`, `~kp_angular`

- 2D 建图（gmapping）：
  - Mock（生成伪地图）：
    python3 experiments/exp3_depth_camera/scripts/run_gmapping_demo.py
    生成：`outputs/gmapping_mock/mock_map.pgm`, `mock_map.yaml`, `trajectory.json`, `scans.json`
  - ROS：
    roslaunch gmapping slam_gmapping.launch
    rosrun map_server map_saver -f my_map

- RTAB-Map：
  - Mock：
    python3 experiments/exp3_depth_camera/scripts/run_rtabmap_demo.py
    生成：`outputs/rtabmap_mock/rtabmap_mock.db`, `point_cloud_mock.ply`, `keyframes.json`, `runlog.json`
  - ROS：查看 `rtabmap_ros` 文档与 `rtabmap.launch`

- ORB_SLAM2（基础示例）：
  - Mock：
    python3 experiments/exp3_depth_camera/scripts/run_orb_slam2_demo.py
    生成：`outputs/orb_mock/keyframes.json`, `sparse_map_mock.ply`, `sparse_map_mock.pcd`, `runlog.json`
  - 真实执行（示例）：
    /path/to/ORB_SLAM2 path_to_vocabulary path_to_settings.yaml path_to_sequence

- ORB_SLAM2 -> OctoMap：
  - Mock 体素化（voxel）并输出占据体素 PLY / mock `.ot`：
    python3 experiments/exp3_depth_camera/scripts/run_orb_to_octomap.py --voxel 0.2
    输出到：`experiments/exp3_depth_camera/outputs/octomap/`
  - 若系统安装 OctoMap 工具，脚本会尝试调用 `octomap_server`（best-effort）

输出目录（默认）
- 根：`experiments/exp3_depth_camera/outputs/`
  - `frames/`：color_detection 可视化帧与 `report.json`
  - `tracker/`：跟踪可视化
  - `gmapping_mock/`：mock 2D map (PGM/YAML)
  - `rtabmap_mock/`：mock RTAB DB、PLY
  - `orb_mock/`：mock ORB keyframes/pointcloud
  - `octomap/`：octomap mock outputs

评估指标与记录
- 相机标定：重投影误差（RMS reprojection error），单目标 < 0.5 px 为理想。
- 颜色检测：Precision/Recall、False Positives、平均检测面积、误报率。
- 跟踪：ID 保持率、ID switch 次数、平均 IoU、跟踪丢失次数。
- 视觉跟随：到达目标距离误差（mm）、角度误差（deg）、控制稳定时间。
- 建图：地图覆盖率、重复区域一致性（loop closure 测试）、地图尺寸与分辨率。
- RTAB/ORB：关键帧数量、MapPoints 数量、重定位性能（回放测试）。

记录建议
- 每次实验在 output 子目录内保存 `runlog.json`，包含参数、时间戳与关键统计值（脚本会生成部分 runlog）。
- 使用 `experiments/tools/end_to_end_aggregator.py`（现有工具）合并多次运行的 `report.json` 以便分析。

调试要点与注意事项
- Mock 模式便于 CI 与无硬件验证，但真实运行前务必检查深度单位（mm vs m）、frame_id 和相机时间戳一致性。
- 如果在真实 ROS 下运行，`color_detection_cv.py` 需要替换为使用 `cv_bridge` 的订阅方式（当前实现为 mock-friendly）。

结束语
如果你希望我将某部分自动化（例如把所有 demo 运行并产出单个 `experiment_report.zip`），我可以实现一键采集/打包脚本并将 `e10` 标为完成。


