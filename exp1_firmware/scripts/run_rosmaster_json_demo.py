#!/usr/bin/env python3
import os, sys, time, threading, importlib.util

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

def start_rosmaster():
    from experiments.mock.Rosmaster_Lib import Rosmaster
    bot = Rosmaster(debug=True)
    return bot

def start_consumer():
    spec = importlib.util.spec_from_file_location('rosmaster_json_consumer', os.path.join(HERE, 'nodes', 'rosmaster_json_consumer.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules['rosmaster_json_consumer'] = mod
    spec.loader.exec_module(mod)
    t = threading.Thread(target=mod.main, daemon=True)
    t.start()
    return mod, t

def main():
    bot = start_rosmaster()
    mod, t = start_consumer()
    try:
        time.sleep(3.0)  # 增加等待时间以查看传感器数据
    except KeyboardInterrupt:
        pass
    print("Rosmaster JSON 演示完成")
    bot.stop()

if __name__ == '__main__':
    main()


