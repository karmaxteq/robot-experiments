#!/usr/bin/env bash
# 如果可用，在ROS中运行move_base + AMCL演示；回退到模拟指令。
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PARAMS_DIR="$ROOT/launch/params"

echo "Attempting to launch move_base demo with params from $PARAMS_DIR"
if command -v roslaunch >/dev/null 2>&1; then
  echo "Found roslaunch - launching move_base demo (you must have move_base and amcl installed)"
  roslaunch move_base move_base.launch \
    map_file:="$ROOT/outputs/gmapping_mock/mock_map.yaml" \
    params_file:="$PARAMS_DIR/move_base_params.yaml"
else
  echo "roslaunch not found. Running mock flow:"
  echo " - Ensure you have a map in $ROOT/outputs/gmapping_mock/mock_map.pgm"
  echo " - To simulate navigation, use the in-process demo and publish /navigation/cmd via visual_follow_controller"
  echo " - This script will create a marker file indicating mock run."
  mkdir -p "$ROOT/outputs/move_base_mock"
  touch "$ROOT/outputs/move_base_mock/run_ok.txt"
  echo "Mock move_base run completed; outputs in $ROOT/outputs/move_base_mock"
fi


