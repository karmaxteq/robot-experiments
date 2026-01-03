import os, sys, time, subprocess

def test_gmapping_loop_creates_log_and_snapshots():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.path.join(project_root, 'mock')}:{env.get('PYTHONPATH','')}"
    script = os.path.join(project_root, 'experiments', 'exp2_lidar', 'scripts', 'run_gmapping_demo.py')
    res = subprocess.run(['python3', script], env=env)
    assert res.returncode == 0
    logdir = os.path.join(project_root, 'experiments', 'exp2_lidar', 'logs')
    assert os.path.exists(logdir)
    # 检查至少有一个快照和循环日志
    snapshots = [f for f in os.listdir(logdir) if f.startswith('map_snapshot_')]
    assert len(snapshots) >= 1
    loop_log = os.path.join(logdir, 'loop_events.log')
    assert os.path.exists(loop_log)


