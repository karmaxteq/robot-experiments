#!/usr/bin/env python3
import os, sys, csv, json
import matplotlib.pyplot as plt

def load_csv(path):
    rows = []
    with open(path, 'r') as f:
        r = csv.reader(f)
        next(r)
        for t, topic, payload in r:
            try:
                obj = json.loads(payload)
            except Exception:
                obj = payload
            rows.append((float(t), topic, obj))
    return rows

def plot_timeseries(csv_path, out_dir):
    rows = load_csv(csv_path)
    os.makedirs(out_dir, exist_ok=True)
    # cmd_vel vx 随时间变化
    times = []
    vxs = []
    ws = []
    for t, topic, obj in rows:
        if topic == '/cmd_vel':
            times.append(t)
            vxs.append(obj.get('vx',0.0))
            ws.append(obj.get('w',0.0))
    if times:
        plt.figure()
        plt.plot([t-times[0] for t in times], vxs, label='vx')
        plt.plot([t-times[0] for t in times], ws, label='w')
        plt.xlabel('t (s)')
        plt.legend()
        outp = os.path.join(out_dir, 'cmd_vel_timeseries.png')
        plt.savefig(outp)
        print('Wrote', outp)

    # amcl 姿态 x,y 随时间变化
    times = []
    xs = []
    ys = []
    thetas = []
    for t, topic, obj in rows:
        if topic == '/amcl_pose':
            times.append(t)
            if isinstance(obj, dict):
                xs.append(obj.get('x',0.0))
                ys.append(obj.get('y',0.0))
                thetas.append(obj.get('theta',0.0))
    if times:
        plt.figure()
        plt.plot([t-times[0] for t in times], xs, label='x')
        plt.plot([t-times[0] for t in times], ys, label='y')
        plt.xlabel('t (s)')
        plt.legend()
        outp = os.path.join(out_dir, 'amcl_xy_timeseries.png')
        plt.savefig(outp)
        print('Wrote', outp)

    # global_plan 路径点数量随时间变化
    times = []
    lens = []
    for t, topic, obj in rows:
        if topic == '/global_plan':
            times.append(t)
            if isinstance(obj, list):
                lens.append(len(obj))
            else:
                lens.append(0)
    if times:
        plt.figure()
        plt.plot([t-times[0] for t in times], lens, label='global_plan_len')
        plt.xlabel('t (s)')
        plt.legend()
        outp = os.path.join(out_dir, 'global_plan_len.png')
        plt.savefig(outp)
        print('Wrote', outp)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: plot_timeseries.py <csv_path>')
        sys.exit(1)
    csv_path = sys.argv[1]
    out_dir = os.path.join(os.path.dirname(csv_path), 'plots')
    plot_timeseries(csv_path, out_dir)


