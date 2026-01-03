import os, sys, time, json, subprocess

def test_color_picker_detailed_report():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(project_root, 'mock')}:{env.get('PYTHONPATH','')}"
    script = os.path.join(project_root, 'experiments', 'xiaoxueqi_color_picker', 'scripts', 'run_color_picker_demo.py')
    res = subprocess.run(['python3', script], env=env)
    assert res.returncode == 0
    # 检查jsonl文件存在性和结构
    from experiments.mock import config as mock_config
    rpt = os.path.join(mock_config.ARTIFACTS_DIR, 'color_pick_report.jsonl')
    assert os.path.exists(rpt)
    with open(rpt, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]
    assert len(lines) >= 1
    obj = json.loads(lines[-1])
    assert 'color' in obj or 'attempts' in obj
    attempts = obj.get('attempts', [])
    assert isinstance(attempts, list)
    if attempts:
        a = attempts[0]
        assert 'actions' in a and isinstance(a['actions'], list)
        # 每个动作应该有名称和时间戳
        for act in a['actions']:
            assert 'name' in act and 'timestamp' in act


