实验三 - 部分：深度相机（框架与演示）

目标
- 在 mock 环境中模拟深度相机输出，完成相机标定、颜色/物体检测与视觉循迹等实验的接口与演示脚本。

文件/结构
- `nodes/depth_camera_demo.py`：模拟深度图和RGB图发布（topic: `/depth`, `/image_raw`），并提供简单的点云或深度处理接口。
- `scripts/run_depth_camera_demo.py`：启动 demo 并发布合成帧以供后续视觉实验使用。

说明
- 真实环境请使用 Astra 或 RealSense 驱动；在 mock 环境中，我们会使用合成数组/消息来模拟帧数据以便进行算法验证。


