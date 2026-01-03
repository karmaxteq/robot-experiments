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
    # 启动 AMCL 节点
    NODE_PATH = os.path.join(HERE, 'nodes', 'amcl_node.py')
    mod, t = load_and_start(NODE_PATH, 'amcl_node')
    try:
        time.sleep(6.0)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


