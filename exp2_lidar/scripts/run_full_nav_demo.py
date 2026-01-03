#!/usr/bin/env python3
"""
运行完整导航演示：
 - 生成/回放扫描
 - 启动 gmapping、costmap、global_planner、local_planner
 - 运行巡逻演示来发布目标
 - 将产物收集到 experiments/artifacts/exp2_run_{ts}/
"""
import os, sys, time, subprocess, shutil

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
ART_DIR = os.path.join(PROJECT_ROOT, 'experiments', 'artifacts', f'exp2_run_{int(time.time())}')
os.makedirs(ART_DIR, exist_ok=True)

def run_cmd(cmd, env=None, wait=True, background=False):
    env = env or os.environ.copy()
    if background:
        return subprocess.Popen(cmd, env=env)
    else:
        return subprocess.run(cmd, env=env, capture_output=True, text=True)

def main():
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(PROJECT_ROOT,'experiments','mock')}:{env.get('PYTHONPATH','')}"

    # 生成合成激光雷达数据
    run_cmd(['python3', os.path.join(PROJECT_ROOT, 'experiments', 'data', 'generate_synthetic_lidar.py'),
             '--output', os.path.join('experiments','data','synthetic_lidar.jsonl'),
             '--frames','50'], env=env)

    # 在后台启动回放
    pb = run_cmd(['python3', os.path.join(PROJECT_ROOT, 'experiments','data','playback_jsonl.py'),
                  '--input', os.path.join('experiments','data','synthetic_lidar.jsonl'),
                  '--topic','/scan','--delay','0.05'], env=env, background=True)

    # 启动 gmapping
    gm = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','scripts','run_gmapping_demo.py')], env=env, background=True)
    time.sleep(0.5)
    # 启动 costmap
    cm = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','nodes','costmap_node.py')], env=env, background=True)
    time.sleep(0.2)
    # 启动全局规划器
    gp = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','nodes','global_planner.py')], env=env, background=True)
    time.sleep(0.2)
    # 启动局部规划器
    lp = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','scripts','run_local_planner_demo.py')], env=env, background=True)
    time.sleep(0.2)
    # 启动跟随器和巡逻
    fo = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','scripts','run_follower_demo.py')], env=env, background=True)
    pa = run_cmd(['python3', os.path.join(PROJECT_ROOT,'experiments','exp2_lidar','scripts','run_patrol_demo.py')], env=env, background=True)

    # 让它们运行一段时间
    time.sleep(6.0)

    # 收集产物
    logs_dir = os.path.join(PROJECT_ROOT, 'experiments', 'exp2_lidar', 'logs')
    if os.path.isdir(logs_dir):
        for f in os.listdir(logs_dir):
            src = os.path.join(logs_dir, f)
            dst = os.path.join(ART_DIR, f)
            try:
                shutil.copy(src, dst)
            except Exception:
                pass

    print('Artifacts collected to', ART_DIR)
    print('Full demo finished')

if __name__ == '__main__':
    main()


