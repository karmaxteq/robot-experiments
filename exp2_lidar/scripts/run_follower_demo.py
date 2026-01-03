#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.join(PROJECT_ROOT, 'experiments', 'mock')
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

def load_and_start(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    NODE_PATH = os.path.join(HERE, 'nodes', 'scan_follower.py')
    mod, t = load_and_start(NODE_PATH, 'scan_follower')
    # 让它运行，同时回放正在馈送 /scan
    try:
        time.sleep(5.0)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


