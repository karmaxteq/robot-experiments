#!/usr/bin/env python3
import os, sys, time, subprocess

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')

def run():
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{COMMON_MOCK}:{env.get('PYTHONPATH','')}"
    # 以模块方式启动聚合器作为后台进程
    agg_cmd = ['python3', os.path.join(PROJECT_ROOT, 'experiments', 'tools', 'end_to_end_aggregator.py')]
    agg_proc = subprocess.Popen(agg_cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.2)
    # 运行颜色选择器演示来生成事件
    demo_cmd = ['python3', os.path.join(PROJECT_ROOT, 'experiments', 'xiaoxueqi_color_picker', 'scripts', 'run_color_picker_demo.py')]
    demo = subprocess.run(demo_cmd, env=env, text=True)
    # 等待聚合器完成写入（聚合器在持续时间后写入）；给予小宽限期
    time.sleep(1.0)
    # 尝试从聚合器 stdout 捕获任何打印的路径
    try:
        out, err = agg_proc.communicate(timeout=0.5)
    except Exception:
        agg_proc.kill()
        out, err = agg_proc.communicate()
    path = None
    for line in out.splitlines():
        if 'Wrote end-to-end report:' in line:
            path = line.split('Wrote end-to-end report:')[-1].strip()
    if path and os.path.exists(path):
        print("Report ready:", path)
        return 0
    else:
        print("Aggregator output:", out, err)
        return 2

if __name__ == '__main__':
    sys.exit(run())


