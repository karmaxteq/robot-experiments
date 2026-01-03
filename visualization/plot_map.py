#!/usr/bin/env python3
import sys, os, glob
try:
    import numpy as np
    from PIL import Image
except Exception:
    np = None
    Image = None

def convert_npy_to_png(src_dir, out_dir=None):
    if out_dir is None:
        out_dir = os.path.join(src_dir, 'pngs')
    os.makedirs(out_dir, exist_ok=True)
    npy_files = sorted(glob.glob(os.path.join(src_dir, 'map_snapshot_*.npy')))
    if not npy_files:
        print("在", src_dir, "中未找到 npy 地图文件")
        return
    for npy in npy_files:
        try:
            arr = __import__('numpy').load(npy) if np is None else np.load(npy)
            # 归一化到 0..255
            data = arr.astype('uint8')
            if Image is None:
                # 如果可用则回退到 matplotlib
                import matplotlib.pyplot as plt
                plt.imsave(os.path.join(out_dir, os.path.splitext(os.path.basename(npy))[0] + '.png'), data, cmap='gray')
            else:
                img = Image.fromarray(data)
                img = img.transpose(Image.FLIP_TOP_BOTTOM)
                outp = os.path.join(out_dir, os.path.splitext(os.path.basename(npy))[0] + '.png')
                img.save(outp)
                print("已保存", outp)
        except Exception as e:
            print("失败", npy, e)

if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'exp2_lidar', 'nodes', '..', 'logs')
    src = os.path.abspath(src)
    convert_npy_to_png(src)


