import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MOCK = os.path.join(ROOT, 'mock')

def run_script(script_rel):
    script = os.path.join(ROOT, script_rel)
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{MOCK}:{env.get('PYTHONPATH','')}"
    result = subprocess.run(['python3', script], env=env, capture_output=True, text=True, timeout=10)
    return result

def test_exp1_unit_tests_exit_zero():
    res = run_script('exp1_firmware/run_mock_unit_tests.py')
    assert res.returncode == 0, f"exp1 unit tests failed: stdout={res.stdout} stderr={res.stderr}"

def test_exp2_integration_exit_zero():
    res = run_script('exp2_lidar/run_exp2_mock_test.py')
    assert res.returncode == 0, f"exp2 mock test failed: stdout={res.stdout} stderr={res.stderr}"


