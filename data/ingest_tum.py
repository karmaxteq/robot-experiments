#!/usr/bin/env python3
import os
import sys
import argparse
import json

try:
    from PIL import Image
    import numpy as np
except Exception:
    Image = None
    np = None

def ingest_depth_means(input_dir, output_file):
    """
    扫描深度图像（常见的TUM命名：depth*.png）并写入包含时间戳和平均深度（如果可读）的JSONL。
    """
    depth_files = sorted([f for f in os.listdir(input_dir) if f.startswith('depth') and f.lower().endswith(('.png','.jpg'))])
    if not depth_files:
        print("在", input_dir, "中未找到深度图像")
        return 1
    with open(output_file, 'w') as out:
        for fname in depth_files:
            path = os.path.join(input_dir, fname)
            mean_depth = None
            if Image is not None:
                try:
                    im = Image.open(path)
                    arr = np.array(im).astype(float)
                    # 朴素方法：计算非零值的平均值作为距离的代理（取决于数据集编码）
                    nz = arr[arr>0]
                    mean_depth = float(nz.mean()) if nz.size>0 else None
                except Exception:
                    mean_depth = None
            entry = {'file': fname, 'mean_depth': mean_depth}
            out.write(json.dumps(entry) + "\\n")
    print("已写入", output_file)
    return 0

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', required=True, help='包含深度图像的TUM序列目录')
    p.add_argument('--output', required=True, help='输出JSONL文件')
    args = p.parse_args()
    return ingest_depth_means(args.input, args.output)

if __name__ == '__main__':
    sys.exit(main())


