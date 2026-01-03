#!/usr/bin/env python3
"""
多次运行 DWA 规划器演示，使用不同的 DWA_GAMMA 值并记录平均前进速度。
输出 CSV 到 experiments/exp2_lidar/tools/dwa_sweep_results.csv
"""
import os, sys, time, subprocess, csv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEMO = os.path.join(PROJECT_ROOT, 'scripts', 'run_dwa_demo.py')
RESULTS = os.path.join(PROJECT_ROOT, 'tools', 'dwa_sweep_results.csv')

def run_once(env):
    cmd = ['python3', DEMO]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    # 通过读取模拟总线输出来收集 cmd_vel 样本比较棘手；改为解析进程日志中的 "DWA publish lin="
    avg = None
    start = time.time()
    lines = []
    while time.time() - start < 5.0:
        out = proc.stdout.readline()
        if not out:
            time.sleep(0.05)
            continue
        lines.append(out)
    proc.terminate()
    # 解析线性值
    vals = []
    for l in lines:
        if 'DWA publish lin=' in l:
            try:
                part = l.split('DWA publish lin=')[1]
                v = float(part.split()[0].strip().strip(','))
                vals.append(v)
            except Exception:
                pass
    if vals:
        avg = sum(vals)/len(vals)
    else:
        avg = 0.0
    return avg, vals

def main():
    gammas = [0.1, 0.3, 0.5, 1.0]
    rows = []
    for g in gammas:
        env = os.environ.copy()
        env['PYTHONPATH'] = f"{os.path.join(PROJECT_ROOT,'mock')}:{env.get('PYTHONPATH','')}"
        env['DWA_GAMMA'] = str(g)
        print('Running sweep gamma=', g)
        avg, vals = run_once(env)
        print(' avg=', avg, 'samples=', len(vals))
        rows.append({'gamma': g, 'avg_lin': avg, 'samples': len(vals)})
        time.sleep(0.5)
    with open(RESULTS, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['gamma','avg_lin','samples'])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print('Wrote', RESULTS)

if __name__ == '__main__':
    main()


