#!/usr/bin/env python3
import re, os, sys
import matplotlib.pyplot as plt

OUT_DIR = os.path.join(os.getcwd(), 'experiments', 'artifacts', 'exp2_log_plots')
os.makedirs(OUT_DIR, exist_ok=True)

def parse_dwa(logpath):
    vals = []
    if not os.path.exists(logpath):
        return vals
    with open(logpath, 'r') as f:
        for line in f:
            m = re.search(r'DWA publish lin=([0-9.+-eE]+)', line)
            if m:
                try:
                    vals.append(float(m.group(1)))
                except:
                    pass
    return vals

def parse_global(logpath):
    lens = []
    if not os.path.exists(logpath):
        return lens
    with open(logpath, 'r') as f:
        for line in f:
            m = re.search(r'published path with (\d+) waypoints', line)
            if m:
                lens.append(int(m.group(1)))
    return lens

def plot_vals(vals, outp, ylabel):
    if not vals:
        print('no data for', outp); return
    plt.figure(figsize=(6,3))
    plt.plot(vals, marker='o')
    plt.xlabel('sample index')
    plt.ylabel(ylabel)
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(outp)
    print('Wrote', outp)

def main():
    dwa_log = '/tmp/dwa.log'
    gp_log = '/tmp/gp.log'
    dwa_vals = parse_dwa(dwa_log)
    gp_vals = parse_global(gp_log)
    plot_vals(dwa_vals, os.path.join(OUT_DIR, 'dwa_lin.png'), 'linear.x')
    plot_vals(gp_vals, os.path.join(OUT_DIR, 'global_plan_len.png'), 'num_waypoints')

if __name__ == '__main__':
    main()


