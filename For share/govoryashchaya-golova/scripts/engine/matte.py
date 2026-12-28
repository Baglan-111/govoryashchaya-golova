"""matte.py <head.mp4> <raw-mask.mp4> <fallback-mask.mkv> <plate.npy> <out.webm> [t1 t2 ...]: альфа-маска двойника по чистой стене (v8, 08.12.2026).

Почему так. Vision даёт силуэт «на глаз»: гладкую форму низкого разрешения, без волосков бороды, и в каждом кадре
заново. На стыке бороды и плеча она то откусывает кусок тела, то возвращает его (это видно по шуму плиты в
этом месте). Любая обработка такой маски (порог, сглаживание) только меняет форму догадки: край бороды выходит
срезанным ножницами. Профессиональный приём для неподвижной камеры: снять фон разницей с чистой плитой.
Стена светлая и стоит на месте (разброс 1–2 уровня яркости), борода, волосы и футболка тёмные, поэтому
прозрачность каждого пикселя считается из самого кадра: насколько его цвет ушёл от стены к цвету тела.

Как считается кадр:
1. Маска Vision (с исправлением кресла из clean_mask.py right) задаёт только полосу поиска: ядро тела
   (сужено на ~8 px) непрозрачно, всё дальше ~27 px от силуэта прозрачно. Откусы Vision глубиной до ~25 px
   попадают в полосу и восстанавливаются по пикселям.
2. Цвет тела F у края: нормированная свёртка цвета ядра наружу.
3. Прозрачность a = проекция (I − B) на (F − B), где B — плита. Шум стены (~2 уровня) срезается порогом 0,04.
4. Там, где тело по цвету близко к фону (кресло за правым плечом, тёмное на тёмном), разница не работает:
   доля маски Vision плавно растёт по мере падения контраста |F − B|, а окно кресла целиком берётся из Vision.
5. Очистка цвета: в полосе пиксель заменяется цветом тела без примеси стены, F = B + (I − B)/a
   (с ограничением ±35 от оценки), иначе на светлом фоне ролика у края был бы ореол.
6. Кресло за спиной двигается вместе со мной: когда я сдвигаюсь вправо, слева из-за бороды выглядывает его
   крыло (около 40% ролика). Там, где в кадре тёмное пятно далеко от уверенного тела Vision (>10 px), а плита
   говорит «стена», это кресло: в этом месте и на ~25 px вокруг разница выключается и край берётся из
   маски Vision с исправлением кресла (clean_mask.py, оба окна). Решение по креслу сглажено во времени
   (максимум по ±3 кадрам, затем среднее по ±2), чтобы край не мигал и не щёлкал. Тёмную бороду на тёмном кресле по пикселям не разделить,
   поэтому в эти моменты край бороды слева сглаженный, как в v3.
8. v9 (08.12, «убери тень стула»): серая дымка у бороды была крылом кресла, которое форма включала лишь часть
   времени. Теперь форма угла — медиана уверенной формы Vision по ±20 кадрам со сдвигом за лицом (кресло и
   провалы бороды короче половины окна и не проходят), а край угла жёсткий (полупрозрачное < ~70% отбрасывается).
7. v8: слева у бороды на кресле край не из порога по одному кадру, а из build_left: уверенная форма Vision
   плюс серое там, где борода была уверенной в соседних ±0,6 с (сдвиг по треку лица), затем голосование
   во времени. Так борода не откусывается, крыло кресла не прирастает, угол не хлопает.
Выход: VP9 с альфой (прямая, не умноженная), без лишних промежуточных файлов (на диске мало места).
С аргументами t1 t2 … пишет только PNG-кадры этих секунд для проверки (рядом с out).
"""
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fblur import gblur  # noqa: E402

W, H, FPS = 1080, 1920, 25
SRC, RAW, MSK, PLATE, OUT = sys.argv[1:6]
TEST = [float(x) for x in sys.argv[6:]]

B = np.load(PLATE).astype(np.float32)
# окно кресла (то же, что в clean_mask.py): здесь фон тёмный, разница с плитой не годится
chair = Image.new('L', (W, H), 0)
ImageDraw.Draw(chair).polygon([(690, 940), (915, 940), (915, 1222), (965, 1300), (690, 1300)], fill=255)
CHAIR = gblur(np.asarray(chair, np.float32) / 255.0, 8)
BL = (B * np.array([.299, .587, .114], np.float32)).sum(-1)
# зоны, где может выглянуть кресло (слева крыло у бороды, справа спинка), с запасом 40 px под размытие
ZONES = [(220, 900, 560, 1350), (640, 890, 1020, 1350)]
ZIN = [(260, 940, 520, 1310), (680, 930, 980, 1310)]


def chair_evidence(gray, raw):
    """Кресло в этом кадре: тёмное там, где плита светлая, и дальше ~10 px от уверенного тела Vision."""
    out = []
    for (x0, y0, x1, y1), (a0, b0, a1, b1) in zip(ZONES, ZIN):
        g = gray[y0:y1, x0:x1].astype(np.float32)
        conf = (raw[y0:y1, x0:x1] > 245).astype(np.float32)
        far = gblur(conf, 2.5) < 0.01
        ev = (g < 90) & far & (BL[y0:y1, x0:x1] > 150)
        inside = np.zeros_like(ev); inside[b0 - y0:b1 - y0, a0 - x0:a1 - x0] = True
        ev = (ev & inside).astype(np.float32)
        out.append(np.clip(gblur(ev, 16) * 25, 0, 1))
    return out


BIG = (160, 840, 620, 1410)   # рамка стыка с запасом под сдвиг головы (левая зона целиком внутри)


def ev_and_raw(gray, raw):
    """проход 1: улики кресла и сырая маска Vision вокруг левой зоны"""
    x0, y0, x1, y1 = BIG
    return chair_evidence(gray, raw), raw[y0:y1, x0:x1].copy()


def clean(avg):
    """чистка формы, как в clean_mask.py: закрытие круглым ядром (дыры до ~12 px) и сглаживание с порогом
    (точки и крапинки Vision меньше ~8 px пропадают)"""
    cl = (gblur((gblur(avg, 6) > 0.15).astype(np.float32), 6) > 0.85).astype(np.float32)
    return gblur(np.maximum(avg, cl), 5) > 0.5


def two_shapes(args):
    """строгая форма (Vision уверена, >245) и мягкая (>190: серое бороды 190–245, а не «может быть» кресла) по большинству трёх кадров;
    одиночный выброс Vision в один кадр не проходит. Бит 1 — строгая, бит 2 — мягкая."""
    p, c, n = args
    out = np.zeros(c.shape, np.uint8)
    for bit, th in ((1, 245), (2, 190)):
        avg = ((p > th).astype(np.float32) + 2 * (c > th) + (n > th)) / 4
        out |= (clean((avg > 0.5).astype(np.float32)) * bit).astype(np.uint8)
    return out


def shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape
    xs0, xs1, ys0, ys1 = max(0, -dx), min(w, w - dx), max(0, -dy), min(h, h - dy)
    if xs1 > xs0 and ys1 > ys0:
        out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = a[ys0:ys1, xs0:xs1]
    return out


LENIENT = True
MEDK = int(os.environ.get('MEDK', '20'))   # v9: медиана формы по ±20 кадрам (0 — старая схема v8)
MK = 15   # память о бороде: ±15 кадров (~0,6 с)


def build_left(R, pool):
    """Форма тела у стыка бороды и плеча (v8).
    Строгая форма (Vision уверена) не берёт кресло, но откусывает бороду, когда Vision на 10–25 кадров
    опускает её в серое. Мягкая форма бороду держит, но иногда берёт и крыло кресла целиком.
    Поэтому мягкое серое принимается только там, где в ближайшие ±0,6 с была уверенная борода (строгие формы
    соседних кадров, сдвинутые вслед за лицом по треку). Борода, ушедшая в серое, остаётся; кресло, где бороды
    не было, не появляется. Затем голосование во времени (left_track), чтобы угол не хлопал."""
    import json
    tr = [json.loads(l) for l in open(os.path.join(os.path.dirname(SRC), 'track.jsonl'))]
    k7 = np.ones(7) / 7
    cx = np.convolve(np.pad([t['cx'] for t in tr], 3, mode='edge'), k7, 'valid')
    cy = np.convolve(np.pad([t['cy'] for t in tr], 3, mode='edge'), k7, 'valid')
    N = len(R)
    sh = pool.map(two_shapes, [(R[max(0, i - 1)], R[i], R[min(N - 1, i + 1)]) for i in range(N)], chunksize=8)
    S1 = [(q & 1) > 0 for q in sh]; S2 = [(q & 2) > 0 for q in sh]
    del sh
    F = []
    for t in range(N):
        M = np.zeros_like(S1[0])
        for k in range(-MK, MK + 1):
            j = min(N - 1, max(0, t + k)); jj = min(len(cx) - 1, j); tt = min(len(cx) - 1, t)
            M |= shift(S1[j], int(round(cx[tt] - cx[jj])), int(round(cy[tt] - cy[jj])))
        if MEDK:
            # v9: медиана уверенной формы по ±MEDK кадрам со сдвигом за лицом. Кресло, которое Vision на несколько
            # кадров объявляет телом, и борода, которую она на 10–25 кадров опускает в серое, — оба выброса короче
            # половины окна, поэтому не проходят. Остаётся то, что держится: борода без кресла.
            acc = np.zeros(S1[0].shape, np.float32); cnt = 0
            for k in range(-MEDK, MEDK + 1):
                j = min(N - 1, max(0, t + k)); jj = min(len(cx) - 1, j); tt = min(len(cx) - 1, t)
                acc += shift(S1[j], int(round(cx[tt] - cx[jj])), int(round(cy[tt] - cy[jj]))); cnt += 1
            F.append(((acc / cnt >= 0.5) * 255).astype(np.uint8))
            continue
        F.append(((S1[t] | (S2[t] & M & LENIENT)) * 255).astype(np.uint8))
    return left_track(F)


TK = 5           # окно сглаживания формы во времени: ±5 кадров, Гаусс σ = 2 кадра
TW = np.exp(-np.arange(-TK, TK + 1) ** 2 / 8.0); TW /= TW.sum()


def left_track(shapes):
    """Форма в углу стыка во времени. На стыке Vision даёт серое около порога, и чистая форма от кадра к кадру
    то заполняет угол, то нет: угол «хлопает» целиком, а на 1–5 кадров Vision иногда объявляет телом всё крыло.
    Поэтому сначала голосование большинством по ±5 кадрам (вес Гаусса): короткие выбросы Vision не проходят вовсе,
    а настоящая перемена формы проходит, когда держится дольше ~0,2 с. Затем край снова мягкий (1,2 px), а смена
    формы растянута на 5 кадров (среднее ±2), чтобы и она не щёлкала."""
    n = len(shapes)
    maj = []
    for i in range(n):
        acc = np.zeros(shapes[0].shape, np.float32)
        for k, wk in zip(range(-TK, TK + 1), TW):
            acc += wk * shapes[min(n - 1, max(0, i + k))]
        maj.append((gblur((acc > 127.5).astype(np.float32), 1.2) * 255 + 0.5).astype(np.uint8))
    out = []
    for i in range(n):
        acc = np.zeros(shapes[0].shape, np.float32)
        for k in range(-2, 3):
            acc += maj[min(n - 1, max(0, i + k))]
        out.append((acc / 5 + 0.5).astype(np.uint8))
    return out


def chair_zone(crops, z):
    """кресло, найденное в кадре, в зоне z (0 — слева у бороды, 1 — справа за плечом), на весь кадр"""
    ch = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = ZONES[z]
    ch[y0:y1, x0:x1] = crops[z]
    return ch


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def matte(args):
    rgb, m, chc, vt = args
    I = rgb.astype(np.float32)
    V = m.astype(np.float32) / 255.0                      # маска Vision с исправлением кресла
    CHL = chair_zone(chc, 0)                              # крыло кресла слева у бороды (найдено в кадре)
    CHR = np.maximum(CHAIR, chair_zone(chc, 1))           # кресло справа (постоянное окно + найденное в кадре)
    CH = np.maximum(CHL, CHR)
    x0, y0, x1, y1 = BIG
    VL = V.copy()
    VL[y0:y1, x0:x1] = vt.astype(np.float32) / 255.0     # готовая форма стыка из build_left (сглажена во времени)
    # v9: полупрозрачное в углу — это крыло кресла, которое форма включает лишь часть времени. Серая дымка
    # тёмного кресла на светлом фоне видна как «тень». Оставляем только то, что держится в форме ≥ ~70% веса.
    VL[y0:y1, x0:x1] = smooth(VL[y0:y1, x0:x1], 0.55, 0.85)
    sil = (V > 0.5).astype(np.float32)
    core = gblur(sil, 3) > 0.995                           # ядро тела, сужено на ~8 px
    outer = gblur(sil, 10) > 0.003                         # дальше ~27 px от силуэта точно стена
    # цвет тела у края: свёртка цвета ядра наружу (мелкий радиус, дальше крупный)
    cw = core.astype(np.float32)
    w1 = gblur(cw, 6); w2 = gblur(cw, 22)
    F1 = np.stack([gblur(I[..., c] * cw, 6) for c in range(3)], -1) / np.maximum(w1, 1e-4)[..., None]
    F2 = np.stack([gblur(I[..., c] * cw, 22) for c in range(3)], -1) / np.maximum(w2, 1e-4)[..., None]
    k = smooth(w1, 0.02, 0.15)[..., None]
    F = k * F1 + (1 - k) * F2
    d = F - B
    dd = (d * d).sum(-1)
    a = ((I - B) * d).sum(-1) / np.maximum(dd, 1.0)
    a = np.clip((a - 0.04) / 0.92, 0, 1)                   # шум стены и кодека
    contrast = np.sqrt(dd)
    w = smooth(contrast, 40, 80) * (1 - CH)                # где разнице можно верить
    # справа на кресле Vision ставит серое (0,16–0,96): там верим только уверенным пикселям, иначе кресло просвечивает
    Vf = V * (1 - CHR) + smooth(V, 0.9, 0.985) * CHR
    # слева так нельзя (v8): на стыке бороды и плеча Vision от кадра к кадру то уверена в бороде (255), то даёт ей
    # серое. Порог >245 вырезал бороду круглыми укусами на 10–25 кадров (это и были «мелкие отрезания» в v3).
    # Здесь форма из build_left: уверенная форма плюс серое там, где борода была уверенной в соседних кадрах
    Vf = Vf * (1 - CHL) + VL * CHL
    alpha = w * a + (1 - w) * Vf
    alpha = np.where(core, 1.0, np.where(outer, alpha, 0.0))
    # у бороды на кресле — только сглаженная форма, без ядра и полосы из сырой Vision: порог по ним превращал
    # плавный переход в «хлопок» углом целиком (ядро ставит альфу 1 сразу, как только Vision дёрнулась)
    alpha = alpha * (1 - CHL) + VL * CHL
    # очистка цвета от примеси стены
    Fs = B + (I - B) / np.maximum(a, 0.05)[..., None]
    Fs = np.clip(Fs, F - 35, F + 35)
    Fc = np.where((a > 0.04)[..., None], Fs, F)
    Fc = w[..., None] * Fc + (1 - w[..., None]) * I       # где верим Vision, цвет как в кадре
    col = np.where(core[..., None], I, Fc)
    out = np.empty((H, W, 4), np.uint8)
    out[..., :3] = np.clip(col + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(alpha * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


def reader(path, fmt, ch, ss=None, n=None):
    cmd = ['ffmpeg', '-v', 'error']
    if ss is not None:
        cmd += ['-ss', '%.3f' % ss]
    cmd += ['-i', path]
    if n is not None:
        cmd += ['-frames:v', str(n)]
    cmd += ['-f', 'rawvideo', '-pix_fmt', fmt, '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = W * H * ch
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            return
        a = np.frombuffer(b, np.uint8)
        yield a.reshape(H, W, ch) if ch > 1 else a.reshape(H, W)


def prepare(pool):
    """проход 1: кресло в каждом кадре (сглажено во времени) и форма стыка слева"""
    er = pool.starmap(ev_and_raw, zip(reader(SRC, 'gray', 1), reader(RAW, 'gray', 1)), chunksize=8)
    ev = [[(c * 255).astype(np.uint8) for c in e] for e, _ in er]
    R = [q for _, q in er]
    del er
    N = len(ev)
    vts = build_left(R, pool)
    del R
    # максимум по ±3 кадрам (кресло выключается заранее, до того как выглянет), потом среднее по ±2 (переход за ~0,2 с, без щелчка)
    mx = [[np.max(np.stack([ev[j][z] for j in range(max(0, i - 3), min(N, i + 4))]), 0) for z in range(len(ZONES))] for i in range(N)]
    chs = []
    for i in range(N):
        chs.append([np.mean(np.stack([mx[j][z] for j in range(max(0, i - 2), min(N, i + 3))]).astype(np.float32), 0) / 255 for z in range(len(ZONES))])
    del mx
    print('кресло найдено в кадрах:', sum(1 for c in chs if max(x.max() for x in c) > 0.5), 'из', N, flush=True)
    return chs, vts


def main():
    with Pool(10) as pool:
        chs, vts = prepare(pool)
    if TEST:
        for t in TEST:
            i = int(round(t * FPS))
            rgb = next(reader(SRC, 'rgb24', 3, t, 1)); m = next(reader(MSK, 'gray', 1, t, 1))
            Image.fromarray(matte((rgb, m, chs[i], vts[i]))).save(OUT.replace('.webm', '_%05.2f.png' % t))
        return
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                            '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '6M', '-auto-alt-ref', '0', '-row-mt', '1', OUT], stdin=subprocess.PIPE)
    n = 0
    with Pool(10) as pool:
        for fr in pool.imap(matte, zip(reader(SRC, 'rgb24', 3), reader(MSK, 'gray', 1), chs, vts), chunksize=2):
            enc.stdin.write(fr.tobytes()); n += 1
            if n % 100 == 0:
                print(n, flush=True)
    enc.stdin.close(); enc.wait()
    print('кадров', n, '→', OUT)


if __name__ == '__main__':
    main()
