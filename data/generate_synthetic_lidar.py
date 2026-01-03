#!/usr/bin/env python3
import os, sys, json, math, argparse

def generate(output, frames=50):
    data = []
    for t in range(frames):
        # 简单旋转障碍物场景 - 使用较小的数组以避免JSON问题
        ranges = [5.0]*36  # 使用36个点而不是360个
        if t % 20 < 8:
            for a in range(17,20):  # 缩小障碍物范围
                ranges[a%36] = 1.0 - 0.02*(t%20)
        data.append({'t': t, 'ranges': ranges})
    with open(output, 'w') as f:
        for entry in data:
            f.write(json.dumps(entry) + "\n")
    print("已将合成激光雷达数据写入", output)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', default='synthetic_lidar.jsonl')
    p.add_argument('--frames', type=int, default=50)
    args = p.parse_args()
    generate(args.output, frames=args.frames)

if __name__ == '__main__':
    main()


