小学期 - 色块识别与抓取 (教学任务)

任务描述
- 基于 ROSMASTER 平台与深度相机，完成机器人对指定颜色块的识别、自动跟踪并抓取色块，抓取后返回并执行三种动作示例。

评分标准
- 能正确识别并抓取目标颜色块（视觉+深度）: 60%
- 自动轨迹与避障（在模拟环境中演示）: 20%
- 抓取后能正确执行三种动作并返回: 20%

文件结构
- `experiments/xiaoxueqi_color_picker/`:
  - `nodes/color_picker_node.py` — 识别、定位并发送抓取命令（mock）。
  - `scripts/run_color_picker_demo.py` — 启动 demo 并演示完整流程。
  - `README.md` — 任务说明与运行步骤。
  - `scripts/run_e2e_color_picker.py` — 端到端演示：向CV检测器发布图像，启动检测器+选择器，并汇总artifacts。

运行（无 ROS，使用统一 mock）
```
python3 experiments/xiaoxueqi_color_picker/scripts/run_color_picker_demo.py
```

端到端演示（CV检测器 + 选择器）

```
python3 experiments/xiaoxueqi_color_picker/scripts/run_e2e_color_picker.py --image_folder /path/to/test_images --delay 0.2
```

注意事项：
- 此脚本启动来自`experiments/exp3_depth_camera/nodes/color_detection_cv.py`的CV检测器，默认从`experiments/exp3_depth_camera/test_images`读取图像的深度/图像发布器，以及选择器节点。然后打印选择器生成的最后artifact条目。


