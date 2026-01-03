import os, sys, subprocess, json

def test_end_to_end_schema():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(project_root, 'experiments', 'mock')}:{env.get('PYTHONPATH','')}"
    cmd = ['python3', os.path.join(project_root, 'experiments', 'tools', 'run_end_to_end.py')]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=15)
    assert res.returncode == 0
    # 查找报告路径
    report_path = None
    for line in res.stdout.splitlines():
        if 'Report ready:' in line:
            report_path = line.split('Report ready:')[-1].strip()
    assert report_path and os.path.exists(report_path)
    with open(report_path, 'r') as f:
        data = json.load(f)
    assert 'generated_at' in data and 'events' in data
    assert isinstance(data['events'], list)
    # 验证事件项结构
    for ev in data['events'][:10]:
        assert 't' in ev and 'topic' in ev and 'msg_type' in ev and 'payload' in ev


