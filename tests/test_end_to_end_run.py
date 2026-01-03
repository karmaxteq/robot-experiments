import os, sys, subprocess, time

def test_end_to_end_run():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(project_root, 'experiments', 'mock')}:{env.get('PYTHONPATH','')}"
    cmd = ['python3', os.path.join(project_root, 'experiments', 'tools', 'run_end_to_end.py')]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=10)
    print(res.stdout, res.stderr)
    assert res.returncode == 0
    # 尝试在标准输出中找到报告路径
    for line in res.stdout.splitlines():
        if 'Report ready:' in line:
            path = line.split('Report ready:')[-1].strip()
            assert os.path.exists(path)
            return
    assert False, "No report path found"


