#!/usr/bin/env python3
"""
依次运行 gmapping 演示和导航演示，收集日志并在 Pillow 可用时将保存的地图 .npy 快照转换为 .png。
"""
import os
import sys
import time
import glob
import subprocess

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGDIR = os.path.join(ROOT, 'logs')
os.makedirs(LOGDIR, exist_ok=True)

SCRIPTS = [
    ('gmapping', 'run_gmapping_demo.py'),
    ('navigation', 'run_navigation_demo.py'),
]

PYMOCK = os.path.join(os.path.dirname(ROOT), 'exp1_firmware', 'mock')
PYTHISMOCK = os.path.join(ROOT, 'mock')

def run_script(script_name, timeout=5):
    script_path = os.path.join(os.path.dirname(__file__), script_name)
    logpath = os.path.join(LOGDIR, os.path.basename(script_name) + '.log')
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{PYMOCK}:{PYTHISMOCK}"
    with open(logpath, 'w') as f:
        f.write(f"=== Running {script_name} ===\n")
        proc = subprocess.Popen(['python3', script_path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
        try:
            start = time.time()
            while True:
                line = proc.stdout.readline()
                if line == '' and proc.poll() is not None:
                    break
                if line:
                    f.write(line)
                    print(line, end='')
                if time.time() - start > timeout:
                    proc.kill()
                    f.write("\n# 达到超时，已终止\n")
                    break
        finally:
            proc.wait()
    return logpath

def convert_maps():
    # 查找 npy 快照并尝试转换为 png
    try:
        from PIL import Image
        import numpy as np
    except Exception:
        print("Pillow 或 numpy 不可用；跳过 PNG 转换。")
        return
    npy_files = glob.glob(os.path.join(ROOT, 'nodes', '..', 'logs', 'map_snapshot_*.npy'))
    for npy in npy_files:
        try:
            arr = np.load(npy)
            # 归一化到 0..255
            data = (arr.astype('uint8'))
            img = Image.fromarray(data)
            png_name = os.path.splitext(os.path.basename(npy))[0] + '.png'
            outp = os.path.join(LOGDIR, png_name)
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
            img.save(outp)
            print("Saved map image:", outp)
        except Exception as e:
            print("Failed to convert", npy, e)

def main():
    results = {}
    for tag, script in SCRIPTS:
        print(f"--- Running {tag} demo ---")
        results[tag] = run_script(script, timeout=8)
    print("Converting any saved .npy maps to PNG...")
    convert_maps()
    print("Done. Logs saved to", LOGDIR)

if __name__ == '__main__':
    main()


