#!/usr/bin/env python3
from PIL import Image, ImageDraw
import os, sys

def make_image(path, color=(255,0,0), size=(320,240)):
    img = Image.new('RGB', size, (0,0,0))
    draw = ImageDraw.Draw(img)
    cx, cy = size[0]//2, size[1]//2
    r = min(size)//4
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=color)
    img.save(path)

def main(folder):
    os.makedirs(folder, exist_ok=True)
    make_image(os.path.join(folder, 'red1.png'), color=(255,0,0))
    make_image(os.path.join(folder, 'green1.png'), color=(0,255,0))
    make_image(os.path.join(folder, 'blue1.png'), color=(0,0,255))
    print("Synthetic images created in", folder)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv)>1 else '.'
    main(out)


