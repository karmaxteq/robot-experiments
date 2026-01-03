#!/usr/bin/env python3
import os
import sys
import threading
import importlib.util
import time

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
NODES_PATH = os.path.join(HERE, 'nodes')

sys.path.insert(0, COMMON_MOCK)

NODE_PATH = os.path.join(NODES_PATH, 'rgb_demo.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('rgb_demo', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['rgb_demo'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    load_and_start(NODE_PATH)
    try:
        time.sleep(2.0)
    except KeyboardInterrupt:
        pass
    # 确保任何后台线程停止
    try:
        import Rosmaster_Lib
        if hasattr(Rosmaster_Lib, 'Rosmaster'):
            # 无操作：实例自行停止
            pass
    except Exception:
        pass

if __name__ == '__main__':
    main()


