"""matte_rvm.py <head.mp4> <vision-mask.mp4> <rvm-alpha.mkv> <out.webm> [t...]: вырезка v10 (08.12.2026, «убери тень стула»).

Robust Video Matting (tools/rvm.py) режет волосы и бороду лучше Vision и стабильно во времени, но кресло за спиной
считает частью человека. Поэтому:
1. всё, что дальше ~15 px от тела по Vision, убирается (крылья кресла, их тонкий контур);
2. у самого тела кресло отличает классификатор пикселя (tools/chairfeat.py, веса work/matte/chair_lr.npz):
   рубчик (направленная фактура) и сероватый цвет против бороды и футболки. Обучен на этом же ролике: кресло там,
   где RVM видит объект, а Vision — фон; тело — тёмное у края внутри уверенной маски. Работает только в зонах у плеч
   и не трогает глубину тела; решение сглажено по ±2 кадрам.
С t… пишет PNG этих секунд рядом с out."""
import os, sys, subprocess
from collections import deque
from multiprocessing import Pool
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fblur import gblur  # noqa
from chairfeat import feats  # noqa
W, H = 1080, 1920
SRC, VIS, RVM, OUT = sys.argv[1:5]
TEST = [float(x) for x in sys.argv[5:]]
M = np.load(os.path.join(os.path.dirname(OUT) if not TEST else 'work/matte', 'chair_lr.npz')) if False else np.load('work/matte/chair_lr.npz')
w, mu, sd = M['w'], M['mu'], M['sd']
Y0, Y1 = 760, 1460                       # полоса плеч и низа головы, где выглядывает кресло
Z = np.zeros((H, W), np.float32)
Z[900:1420, 180:560] = 1; Z[880:1420, 600:1040] = 1   # зоны слева у бороды и справа за плечом
ZONE = gblur(Z, 20)[Y0:Y1]
def poly(X):
    n = X.shape[-1]
    return np.concatenate([X, np.stack([X[..., i] * X[..., j] for i in range(n) for j in range(i, n)], -1)], -1)
def chair_raw(args):
    rgb, v = args
    vv = v[Y0:Y1].astype(np.float32) / 255
    P = (poly(feats(rgb[Y0:Y1])) - mu) / sd
    p = 1 / (1 + np.exp(-(P @ w[:-1] + w[-1])))
    c = np.clip((gblur(p, 2.5) - 0.35) / 0.3, 0, 1)
    deep = gblur((vv > 0.98).astype(np.float32), 14) > 0.995
    c[deep] = 0
    return (c * ZONE).astype(np.float32)
def final(rgb, v, r, c):
    V = v.astype(np.float32) / 255; A = r.astype(np.float32) / 255
    near = gblur((V > 0.5).astype(np.float32), 6)
    keep = np.clip(near / 0.02, 0, 1)                 # ~15 px от тела Vision
    A = A * keep
    L = rgb[Y0:Y1].astype(np.float32) @ np.array([.299, .587, .114], np.float32)
    wall = gblur((L > 150).astype(np.float32), 2.5) > 0.03
    c = c * (1 - (wall & (V[Y0:Y1] > 0.9)))        # край плеча/щеки на стене не трогать (иначе светлая полоска)
    a = A[Y0:Y1] * (1 - gblur(c, 1.5))
    # тонкие остатки (контур кресла тоньше ~5 px) убираются открытием, но только рядом с вырезанным креслом
    b = (a > 0.5).astype(np.float32)
    op = gblur((gblur(b, 2.5) > 0.97).astype(np.float32), 2.5) > 0.03
    near_c = gblur((c > 0.3).astype(np.float32), 8) > 0.05
    a = np.where(near_c & ~op, 0, a)
    A[Y0:Y1] = gblur(a, 0.8) * near_c + a * (~near_c)
    out = np.empty((H, W, 4), np.uint8); out[..., :3] = rgb; out[..., 3] = np.clip(A * 255 + .5, 0, 255).astype(np.uint8)
    return out
def reader(path, fmt, ch):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', fmt, '-'], stdout=subprocess.PIPE); n = W * H * ch
    while True:
        b = p.stdout.read(n)
        if len(b) < n: return
        a = np.frombuffer(b, np.uint8); yield a.reshape(H, W, ch) if ch > 1 else a.reshape(H, W)
def main():
    with Pool(10) as pool:
        C = pool.map(chair_raw, zip(reader(SRC, 'rgb24', 3), reader(VIS, 'gray', 1)), chunksize=4)
    N = len(C)
    Cs = [np.mean(np.stack(C[max(0, i - 2):i + 3]), 0) for i in range(N)]
    if TEST:
        idx = {int(round(t * 25)): t for t in TEST}
        for i, (rgb, v, r) in enumerate(zip(reader(SRC, 'rgb24', 3), reader(VIS, 'gray', 1), reader(RVM, 'gray', 1))):
            if i in idx: Image.fromarray(final(rgb, v, r, Cs[i])).save(OUT.replace('.webm', '_%05.2f.png' % idx[i]))
        return
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '25', '-i', '-',
                            '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '6M', '-auto-alt-ref', '0', '-row-mt', '1', OUT], stdin=subprocess.PIPE)
    for i, (rgb, v, r) in enumerate(zip(reader(SRC, 'rgb24', 3), reader(VIS, 'gray', 1), reader(RVM, 'gray', 1))):
        enc.stdin.write(final(rgb, v, r, Cs[i]).tobytes())
    enc.stdin.close(); enc.wait(); print('кадров', N, '→', OUT)
if __name__ == '__main__':
    main()
