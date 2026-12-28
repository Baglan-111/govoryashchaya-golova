"""plate2.py <head.mp4> <mask.mp4> <out.npy> [step]: неподвижный фон (стена И кресло) для неподвижной камеры.

Почему не plate.py: там фоном считалась только стена. Но за спиной стоит кресло, и когда двойник сдвигается
вправо (7,0 с, 13,7 с, 14,8 с), из-за левого плеча выглядывает его левое крыло. Плита со стеной в этом месте
делала тёмное кресло «телом». Здесь фон — то, что в пикселе стоит на месте: медиана по кадрам, где Vision
не уверена, что это человек (маска < 250; кресло она красит серым, поэтому оно попадает в выборку).
Рядом пишется надёжность: разброс значений вокруг медианы. Где он большой (в пикселе то борода, то фон),
matte.py не доверяет разнице и берёт маску Vision.
"""
import subprocess
import sys

import numpy as np
from PIL import Image

from fblur import gblur

src, msk, out = sys.argv[1], sys.argv[2], sys.argv[3]
step = int(sys.argv[4]) if len(sys.argv) > 4 else 3
W, H = 1080, 1920


def reader(path, fmt, ch):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', fmt, '-'], stdout=subprocess.PIPE)
    n = W * H * ch
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            return
        a = np.frombuffer(b, np.uint8)
        yield a.reshape(H, W, ch) if ch > 1 else a.reshape(H, W)


R, M = [], []
for i, (rgb, m) in enumerate(zip(reader(src, 'rgb24', 3), reader(msk, 'gray', 1))):
    if i % step == 0:
        R.append(rgb.copy()); M.append(m.copy())
R = np.stack(R); M = np.stack(M)
print('кадров в выборке', len(R))

med = np.zeros((H, W, 3), np.float32); mad = np.full((H, W), 255, np.float32); cnt = np.zeros((H, W), np.int32)
for y0 in range(0, H, 48):
    y1 = min(H, y0 + 48)
    r = R[:, y0:y1].astype(np.float32)
    ok = M[:, y0:y1] < 250
    r[~ok] = np.nan
    md = np.nanmedian(r, axis=0)
    med[y0:y1] = np.nan_to_num(md)
    mad[y0:y1] = np.nan_to_num(np.nanmedian(np.abs(r - md[None]), axis=0).mean(-1), nan=255)
    cnt[y0:y1] = ok.sum(0)
seen = cnt >= 8
mad[~seen] = 255

plate = med.copy(); have = seen.copy()
for sig in (4, 10, 25, 60, 150, 400):
    wb = gblur(seen.astype(np.float32), sig)
    for c in range(3):
        v = gblur(med[..., c] * seen, sig) / np.maximum(wb, 1e-6)
        plate[..., c] = np.where(have, plate[..., c], v)
    have = have | (wb > 1e-4)
np.save(out, plate.astype(np.float32))
np.save(out.replace('.npy', '-mad.npy'), mad.astype(np.float32))
Image.fromarray(np.clip(plate, 0, 255).astype(np.uint8)).save(out.replace('.npy', '.png'))
Image.fromarray(np.clip(mad * 20, 0, 255).astype(np.uint8)).save(out.replace('.npy', '-mad.png'))
print('стена/кресло видны: %.1f%% кадра; разброс вокруг медианы: медиана %.2f' % (seen.mean() * 100, np.median(mad[seen])))
