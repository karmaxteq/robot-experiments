实验可视化工具
=================================

此文件夹包含用于可视化模拟实验输出的小型工具：

- `plot_map.py`：加载 `exp2_lidar` 保存的 npy 地图快照并保存显示 PNG。
- `show_color_report.py`：读取 `experiments/artifacts/color_pick_report.jsonl` 并生成每个颜色的成功次数摘要和 PNG 条形图。
- `monitor_topics.py`：订阅模拟主题并打印接收到的消息（用于调试）。

运行示例：

```bash
# 绘制地图
python3 experiments/visualization/plot_map.py /path/to/experiments/exp2_lidar/nodes/../logs

# 显示颜色报告
python3 experiments/visualization/show_color_report.py
```


