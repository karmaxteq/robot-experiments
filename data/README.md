数据集导入与回放
=========================

此文件夹包含辅助脚本，用于将公共数据集（TUM RGB-D、KITTI）或合成样本
转换为轻量级的JSON行格式，并将其回放到统一的模拟主题中（`/depth`、`/scan`、`/depth_camera/color_detect`）。

重要提示：此存储库不包含大型公共数据集。请使用以下脚本导入您的本地副本。

文件说明：
- `ingest_tum.py`：扫描TUM RGB-D序列目录并导出包含每帧深度摘要的JSONL文件。
- `generate_synthetic_lidar.py`：生成小型合成激光雷达JSONL，用于快速gmapping/导航测试。
- `playback_jsonl.py`：将JSONL文件发布到模拟主题，用于演示/测试。

使用示例：

- 导入（需要Pillow）：
  ```bash
  python3 experiments/data/ingest_tum.py --input /path/to/rgbd_dataset_freiburg1_xyz --output /path/to/out.jsonl
  ```

- 生成合成激光雷达：
  ```bash
  python3 experiments/data/generate_synthetic_lidar.py --output synthetic_scan.jsonl
  ```

- 回放到模拟主题：
  ```bash
  PYTHONPATH=experiments/mock python3 experiments/data/playback_jsonl.py --input synthetic_scan.jsonl
  ```


