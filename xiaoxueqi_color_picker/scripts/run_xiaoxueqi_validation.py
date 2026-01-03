#!/usr/bin/env python3
"""
小学期项目验证脚本
验证色块识别与抓取系统的完整功能
"""

import os
import sys
import time
import json
import subprocess
from pathlib import Path

def run_command(cmd, description):
    """运行命令并显示结果"""
    print(f"\n=== {description} ===")
    print(f"运行命令: {cmd}")

    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=PROJECT_ROOT)
        if result.returncode == 0:
            print("SUCCESS: 命令执行成功")
            if result.stdout.strip():
                print("输出:")
                print(result.stdout)
        else:
            print("ERROR: 命令执行失败")
            print("错误输出:")
            print(result.stderr)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        print(f"ERROR: 命令执行异常: {e}")
        return False, "", str(e)

def check_artifacts():
    """检查artifacts文件"""
    print("\n=== 检查Artifacts ===")

    # 检查全局artifacts
    global_artifacts = Path(PROJECT_ROOT) / "experiments" / "artifacts" / "color_pick_report.jsonl"
    if global_artifacts.exists():
        print(f"SUCCESS: 全局artifacts文件存在: {global_artifacts}")
        with open(global_artifacts, 'r') as f:
            lines = f.readlines()
            print(f"  - 包含 {len(lines)} 条记录")
            if lines:
                last_record = json.loads(lines[-1].strip())
                print(f"  - 最后记录: {last_record.get('color', 'unknown')} - {last_record.get('attempts', [{}])[-1].get('result', 'unknown')}")
    else:
        print(f"ERROR: 全局artifacts文件不存在: {global_artifacts}")

    # 检查项目artifacts目录
    project_artifacts = Path(PROJECT_ROOT) / "experiments" / "xiaoxueqi_color_picker" / "artifacts"
    if project_artifacts.exists():
        print(f"SUCCESS: 项目artifacts目录存在: {project_artifacts}")
    else:
        print(f"ERROR: 项目artifacts目录不存在: {project_artifacts}")

def validate_system():
    """验证系统功能"""
    print("\n=== 小学期项目功能验证 ===")

    success_count = 0
    total_tests = 0

    # 测试1: 基本演示脚本
    total_tests += 1
    cmd = "cd /media/karma/cipan/pycharm/jqr-xxq && export PYTHONPATH=$PWD/experiments/mock:$PYTHONPATH && timeout 10s python3 experiments/xiaoxueqi_color_picker/scripts/run_color_picker_demo.py"
    success, stdout, stderr = run_command(cmd, "测试1: 基本颜色抓取演示")
    if success and "Grab SUCCESS" in stdout:
        success_count += 1
        print("SUCCESS: 检测到成功的抓取操作")
    else:
        print("ERROR: 未检测到成功的抓取操作")

    # 测试2: 端到端演示脚本
    total_tests += 1
    cmd = "cd /media/karma/cipan/pycharm/jqr-xxq && export PYTHONPATH=$PWD/experiments/mock:$PYTHONPATH && python3 experiments/xiaoxueqi_color_picker/scripts/run_e2e_color_picker.py --image_folder experiments/exp3_depth_camera/test_images --delay 0.2"
    success, stdout, stderr = run_command(cmd, "测试2: 端到端颜色抓取演示")
    if success and "Artifact summary" in stdout:
        success_count += 1
        print("SUCCESS: 端到端演示成功运行")
    else:
        print("ERROR: 端到端演示运行失败")

    # 测试3: 检查Mock环境配置
    total_tests += 1
    try:
        sys.path.insert(0, os.path.join(PROJECT_ROOT, 'experiments', 'mock'))
        import config as mock_config
        print("\n=== 测试3: Mock配置检查 ===")
        print(f"SUCCESS: FILTER_WINDOW: {getattr(mock_config, 'FILTER_WINDOW', 'default')}")
        print(f"SUCCESS: PICKER_RETRIES: {getattr(mock_config, 'PICKER_RETRIES', 'default')}")
        print(f"SUCCESS: GRASP_Z_OFFSET: {getattr(mock_config, 'GRASP_Z_OFFSET', 'default')}")
        success_count += 1
    except Exception as e:
        print(f"\n=== 测试3: Mock配置检查 ===")
        print(f"ERROR: Mock配置检查失败: {e}")

    # 测试4: 检查项目文件完整性
    total_tests += 1
    print("\n=== 测试4: 项目文件完整性检查 ===")
    required_files = [
        "experiments/xiaoxueqi_color_picker/nodes/color_picker_node.py",
        "experiments/xiaoxueqi_color_picker/scripts/run_color_picker_demo.py",
        "experiments/xiaoxueqi_color_picker/scripts/run_e2e_color_picker.py",
        "experiments/xiaoxueqi_color_picker/README.md",
        "experiments/mock/config.py",
        "experiments/exp3_depth_camera/nodes/color_detection_cv.py",
        "experiments/exp3_depth_camera/nodes/depth_image_publisher.py"
    ]

    missing_files = []
    for file_path in required_files:
        full_path = os.path.join(PROJECT_ROOT, file_path)
        if os.path.exists(full_path):
            print(f"SUCCESS: {file_path}")
        else:
            print(f"ERROR: {file_path} (缺失)")
            missing_files.append(file_path)

    if not missing_files:
        success_count += 1
        print("SUCCESS: 所有必需文件都存在")
    else:
        print(f"ERROR: 缺少 {len(missing_files)} 个文件")

    # 检查artifacts
    check_artifacts()

    # 总结
    print("\n=== 验证总结 ===")
    print(f"总测试数: {total_tests}")
    print(f"成功测试: {success_count}")
    print(f"成功率: {success_count/total_tests*100:.1f}%")

    if success_count == total_tests:
        print("SUCCESS: 小学期项目验证通过！所有功能正常工作。")
        return True
    else:
        print("WARNING: 小学期项目存在问题，请检查上述失败的测试。")
        return False

if __name__ == "__main__":
    PROJECT_ROOT = "/media/karma/cipan/pycharm/jqr-xxq"

    print("小学期 - 色块识别与抓取项目验证")
    print("=" * 50)

    success = validate_system()

    if success:
        print("\nSUCCESS: 项目验证成功！可以正常运行小学期实验。")
    else:
        print("\nERROR: 项目验证失败！请修复上述问题后再运行。")
        sys.exit(1)
