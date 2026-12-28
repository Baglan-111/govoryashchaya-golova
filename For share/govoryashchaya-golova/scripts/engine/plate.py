"""plate.py <head.mp4> <mask.mp4> <out.npy> [step]: чистая плита фона (стена без человека) для неподвижной камеры.

Каждый N-й кадр: пиксель считается стеной, если маска Vision далеко от человека (размытая маска < 1/255,
это примерно расширение силуэта на 25 px, чтобы не захватить волоски бороды и тень). По таким пикселям
берётся среднее за весь ролик. Места, где стена ни разу не открылась (за телом), заполняются
нормированной свёрткой от соседних открытых пикселей: стена гладкая, поэтому заливка ровная.
Пишет float32 HxWx3 и печатает разброс стены во времени (шум кодека), чтобы знать порог шума.
"""
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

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
        yield np.frombuffer(b, np.uint8).reshape(H, W, ch) if ch > 1 else np.frombuffer(b, np.uint8).reshape(H, W)


def fill(mean, seen):
    """нормированная свёртка от открытых пикселей к закрытым, от мелкого радиуса к крупному"""
    plate = mean.copy(); have = seen.copy()
    for sig in (4, 10, 25, 60, 150, 400):
        wb = gblur(seen.astype(np.float32), sig)
        for c in range(3):
            v = gblur(mean[..., c] * seen, sig) / np.maximum(wb, 1e-6)
            plate[..., c] = np.where(have, plate[..., c], v)
        have = have | (wb > 1e-4)
    return plate


def accumulate(radius, ref=None, tol=18):
    S = np.zeros((H, W, 3), np.float64); S2 = np.zeros((H, W, 3), np.float64); C = np.zeros((H, W), np.float64)
    for i, (rgb, m) in enumerate(zip(reader(src, 'rgb24', 3), reader(msk, 'gray', 1))):
        if i % step:
            continue
        w = np.asarray(Image.fromarray(((m > 8) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))) == 0
        f = rgb.astype(np.float64)
        if ref is not None:   # второй проход: только то, что похоже на стену (Vision иногда пропускает бороду и плечо)
            w &= np.abs(f - ref).max(-1) < tol
        w = w.astype(np.float64)
        S += f * w[..., None]; S2 += f * f * w[..., None]; C += w
    seen = C > 0
    mean = np.where(seen[..., None], S / np.maximum(C, 1)[..., None], 0)
    var = np.where(seen[..., None], S2 / np.maximum(C, 1)[..., None] - mean ** 2, 0)
    return mean, seen, np.sqrt(np.maximum(var, 0)).mean(-1), C


# проход 1: только пиксели далеко от человека (~50 px), заливка даёт гладкую оценку стены всюду
m1, s1, _, _ = accumulate(20)
est = fill(m1, s1)
# проход 2: ближе к человеку (~15 px), но берём пиксель, только если он похож на стену из прохода 1
mean, seen, sd, C = accumulate(6, est)
print('видна стена: %.1f%% кадра; разброс во времени, медиана %.2f, 95%% %.2f, макс %.1f' % (seen.mean() * 100, np.median(sd[C > 20]), np.percentile(sd[C > 20], 95), sd[C > 20].max()))
plate = fill(mean, seen)
np.save(out, plate.astype(np.float32))
Image.fromarray(np.clip(plate, 0, 255).astype(np.uint8)).save(out.replace('.npy', '.png'))
Image.fromarray((np.clip(sd * 20, 0, 255)).astype(np.uint8)).save(out.replace('.npy', '-sd.png'))
print('готово', out)
