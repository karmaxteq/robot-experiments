import os, sys, time

def test_color_picker_creates_artifact():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    import experiments.mock as mockpkg
    # 运行演示
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(project_root, 'mock')}:{env.get('PYTHONPATH','')}"
    # 执行脚本
    import subprocess
    res = subprocess.run(['python3', os.path.join(project_root, 'experiments', 'xiaoxueqi_color_picker', 'scripts', 'run_color_picker_demo.py')], env=env)
    assert res.returncode == 0
    # 检查产物
    from experiments.mock import config
    rpt = os.path.join(config.ARTIFACTS_DIR, 'color_pick_report.txt')
    assert os.path.exists(rpt), "artifact report not created"
    with open(rpt, 'r') as f:
        lines = f.read().strip().splitlines()
    assert len(lines) >= 1


