#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
sys.path.insert(0, COMMON_MOCK)

NODE_PATH = os.path.join(HERE, 'nodes', 'karto_demo.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('karto_demo', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['karto_demo'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    load_and_start(NODE_PATH)
    try:
        time.sleep(1.0)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()


