#!/usr/bin/env python3
import os, sys, time, argparse

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--folder', required=True)
    p.add_argument('--delay', type=float, default=0.2)
    args = p.parse_args()
    from experiments.exp3_depth_camera.nodes.depth_image_publisher import publish_images_from_folder
    publish_images_from_folder(args.folder, delay=args.delay)

if __name__ == '__main__':
    main()


