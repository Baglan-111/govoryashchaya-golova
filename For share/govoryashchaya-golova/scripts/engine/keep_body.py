"""Оставляет в маске только связную область тела (заливка от низа кадра по центру), острова кресла выкидывает.
Заливка (в Pillow она на Python) идёт на копии в 1/4 размера, результат растягивается и пересекается с полной маской.
ffmpeg … -f rawvideo gray | python3 keep_body.py W H | ffmpeg -f rawvideo gray …"""
import sys
from PIL import Image, ImageDraw, ImageChops, ImageFilter
W, H = int(sys.argv[1]), int(sys.argv[2]); n = W * H; w, h = W // 4, H // 4
inp, out = sys.stdin.buffer, sys.stdout.buffer
BIN = [0] * 128 + [255] * 128; ONLY = [255 if v == 128 else 0 for v in range(256)]
while True:
    buf = inp.read(n)
    if len(buf) < n: break
    full = Image.frombytes("L", (W, H), buf).point(BIN)
    sm = full.resize((w, h), Image.BILINEAR).point(BIN)
    seed = next(((x, h - 2) for x in (w // 2, w // 3, 2 * w // 3) if sm.getpixel((x, h - 2)) == 255), None)
    if seed: ImageDraw.floodfill(sm, seed, 128)
    gate = sm.point(ONLY).filter(ImageFilter.MaxFilter(3)).resize((W, H), Image.NEAREST)
    out.write(ImageChops.multiply(full, gate).tobytes())
