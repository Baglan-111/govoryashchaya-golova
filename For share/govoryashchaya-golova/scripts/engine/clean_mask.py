"""clean_mask.py W H [right]: маска двойника без кресла и без ступенек у шеи (v5, 08.12.2026).
ffmpeg … -f rawvideo gray (сырая маска Vision) | python3 clean_mask.py W H | ffmpeg -f rawvideo gray …

Почему не prep_head4: там вся маска шла через порог 235, эрозию и дилатацию квадратом 3×3, а итог брался как минимум
с исходной. Срез кресла получался из квадратов и сидел на 30 px выше настоящего плеча, а у бороды слева порог
оставлял бугорок. На контуре у шеи это выглядело как мелкие вырезы.

Здесь контур везде берётся из маски Vision как есть. Правятся два окна у шеи (координаты исходного видео 1080×1920,
камера неподвижна): справа за плечом стоит кресло, слева на стыке бороды и плеча Vision не уверена и даёт
полупрозрачные полосы. В окне тело — это пиксели, где Vision
уверена (>245): кресло у неё серое, а плечо под креслом белое, поэтому порог проходит ровно по настоящему плечу.
Плечо дышит на ±13 px, поэтому линия считается в каждом кадре: среднее трёх соседних кадров (1:2:1) против
мерцания, закрытие круглым ядром от дыр, размытие Гаусса и порог, чтобы срез стал плавной линией без ступенек. Края окна растушёваны на 24 px,
переход к обычному контуру незаметен."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = int(sys.argv[1]), int(sys.argv[2])
n = W * H
# окна (исходные координаты): справа от бороды до места, где плечо выходит из-за кресла; слева стык бороды и плеча
WINDOWS = [[(690, 940), (915, 940), (915, 1222), (965, 1300), (690, 1300)],
           [(280, 1030), (475, 1030), (475, 1250), (280, 1250)]]
if len(sys.argv) > 3 and sys.argv[3] == 'right':   # v6: левое окно не нужно, у бороды на фоне стены край даёт matte.py
    WINDOWS = WINDOWS[:1]
FEATHER = 24
WIN = []
for poly in WINDOWS:
    win = Image.new('L', (W, H), 0)
    ImageDraw.Draw(win).polygon(poly, fill=255)
    # растушёвка внутрь окна: снаружи окна правка не действует вовсе
    inner = win.filter(ImageFilter.MinFilter(2 * (FEATHER // 2) + 1)).filter(ImageFilter.GaussianBlur(FEATHER / 2.5))
    P = np.minimum(np.asarray(win, np.float32), np.asarray(inner, np.float32)) / 255.0
    xs, ys = [q[0] for q in poly], [q[1] for q in poly]
    x0, y0, x1, y1 = min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4   # рамка окна, считаем только внутри неё
    WIN.append((x0, y0, x1, y1, P[y0:y1, x0:x1]))


def frames():
    while True:
        buf = sys.stdin.buffer.read(n)
        if len(buf) < n:
            return
        yield np.frombuffer(buf, np.uint8).reshape(H, W)


def fix(prev, cur, nxt):
    out = cur.copy()
    for x0, y0, x1, y1, Pc in WIN:
        b = lambda f: (f[y0:y1, x0:x1] > 245).astype(np.float32)
        avg = Image.fromarray(((b(prev) + 2 * b(cur) + b(nxt)) / 4 * 255).astype(np.uint8))
        # закрытие круглым ядром: дыры внутри тела до ~12 px заливаются, граница возвращается на место (квадратных ступенек нет)
        cl = avg.filter(ImageFilter.GaussianBlur(6)).point(lambda v: 255 if v > 38 else 0)
        cl = cl.filter(ImageFilter.GaussianBlur(6)).point(lambda v: 255 if v > 217 else 0)
        sm = Image.fromarray(np.maximum(np.asarray(avg), np.asarray(cl))).filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 127 else 0)
        sm = np.asarray(sm.filter(ImageFilter.GaussianBlur(1.2)), np.float32)
        raw = cur[y0:y1, x0:x1].astype(np.float32)
        out[y0:y1, x0:x1] = np.clip(raw + Pc * (sm - raw), 0, 255).astype(np.uint8)   # в окне контур целиком из сглаженной формы: и кресло срезано, и полупрозрачные пятна внутри тела закрыты
    return out


it = frames(); prev = cur = next(it, None)
if cur is not None:
    for nxt in it:
        sys.stdout.buffer.write(fix(prev, cur, nxt).tobytes()); prev, cur = cur, nxt
    sys.stdout.buffer.write(fix(prev, cur, cur).tobytes())
