#!/usr/bin/env python3
import os, json, collections, sys
# 确保项目根目录可导入
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
from experiments.mock import config as mock_config
import matplotlib.pyplot as plt

def summarize_report(path=None):
    if path is None:
        path = os.path.join(mock_config.ARTIFACTS_DIR, 'color_pick_report.jsonl')
    if not os.path.exists(path):
        print("Report not found:", path)
        return None
    stats = collections.Counter()
    entries = []
    with open(path, 'r') as f:
        for line in f:
            try:
                obj = json.loads(line)
                entries.append(obj)
                # obj 可能包含尝试列表
                res = obj.get('attempts') and obj['attempts'][-1]['result'] or obj.get('result')
                color = obj.get('color') or (obj.get('color') if 'color' in obj else (obj.get('attempts')[0]['attempt'] if obj.get('attempts') else 'unknown'))
                # 尝试推断颜色
                if 'color' in obj:
                    last = obj.get('attempts')[-1] if obj.get('attempts') else {}
                    stats[(obj['color'], last.get('result',''))] += 1
            except Exception:
                continue
    return entries, stats

def plot_stats(stats, out_png=None):
    # 统计键为 (颜色, 结果)
    by_color = {}
    for (color, result), cnt in stats.items():
        by_color.setdefault(color, {})[result] = cnt
    colors = list(by_color.keys())
    success = [by_color[c].get('SUCCESS',0) for c in colors]
    fail = [by_color[c].get('FAIL',0) for c in colors]
    x = range(len(colors))
    plt.figure(figsize=(6,3))
    plt.bar(x, success, color='g', label='success')
    plt.bar(x, fail, bottom=success, color='r', label='fail')
    plt.xticks(x, colors)
    plt.legend()
    if out_png:
        plt.savefig(out_png)
        print("统计图像已保存到", out_png)
    else:
        plt.show()

if __name__ == '__main__':
    entries, stats = summarize_report()
    if stats:
        out = os.path.join(mock_config.ARTIFACTS_DIR, 'color_pick_stats.png')
        plot_stats(stats, out_png=out)
    else:
        print("没有统计数据可绘制")


