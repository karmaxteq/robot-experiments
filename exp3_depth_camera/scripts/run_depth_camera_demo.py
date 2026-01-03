#!/usr/bin/env python3
import os, sys, time, importlib.util, threading

HERE = os.path.dirname(os.path.dirname(__file__))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
sys.path.insert(0, COMMON_MOCK)

import rospy

NODE_PATH = os.path.join(HERE, 'nodes', 'depth_camera_demo.py')

def load_and_start(path):
    spec = importlib.util.spec_from_file_location('depth_camera_demo', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['depth_camera_demo'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    load_and_start(NODE_PATH)
    try:
        time.sleep(1.5)
    except KeyboardInterrupt:
        pass
    rospy.shutdown()

if __name__ == '__main__':
    main()


