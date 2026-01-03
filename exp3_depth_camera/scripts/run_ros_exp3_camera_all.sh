#!/usr/bin/env bash
# 帮助脚本在ROS环境中启动实验3节点（非打包）。
# 如果打包节点，请调整路径并使用rosrun/roslaunch。

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY=$(which python3 || echo python3)

echo "Starting ROS wrapper cmd..."
"$PY" "$ROOT/nodes/ros_wrapper_cmd.py" &
RW_PID=$!

echo "Note: For full ROS integration, package nodes and use roslaunch with launch/exp3_camera_all.launch"
echo "Started ros_wrapper_cmd.py (pid=$RW_PID)"


