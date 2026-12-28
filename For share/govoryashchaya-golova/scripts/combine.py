"""combine.py <src.mp4> <ma2-pha.mkv> <limit-cut.webm|none> <out.webm> [R]
Итоговая вырезка: цвет из исходника, альфа MatAnyone 2, ограниченная контуром прежней вырезки с запасом R px (по умолчанию 4).
Зачем ограничение: MatAnyone держит ткань и волосы, но то, что на первом кадре почти не видно (крыло кресла), считает
человеком. Прежняя вырезка (Vision) кресло обычно исключает. min() берёт у каждой её сильную сторону.
limit = none — без ограничения (если в листе сравнения помех нет).
Запуск: ~/models/matanyone2-src/.venv/bin/python -I combine.py ...  (нужен cv2 из этого окружения)
"""
import sys, subprocess, json, numpy as np, cv2
SRC, MA, LIM, OUT = sys.argv[1:5]
R = int(sys.argv[5]) if len(sys.argv) > 5 else 4
st = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                                '-of', 'json', SRC], capture_output=True, text=True).stdout)['streams'][0]
W, H, FPS = st['width'], st['height'], st['r_frame_rate']
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*R+1, 2*R+1))
def reader(args, ch):
    p = subprocess.Popen(['ffmpeg', '-v', 'error'] + args + ['-f', 'rawvideo', '-pix_fmt', {1: 'gray', 3: 'rgb24', 4: 'rgba'}[ch], '-'], stdout=subprocess.PIPE)
    n = W*H*ch
    while True:
        b = p.stdout.read(n)
        if len(b) < n: return
        a = np.frombuffer(b, np.uint8); yield a.reshape(H, W, ch) if ch > 1 else a.reshape(H, W)
def none():
    while True: yield None
def final(rgb, ma, lim):
    a = ma.astype(np.float32)/255
    if lim is not None:
        shape = (lim[..., 3] > 100).astype(np.uint8)
        a = np.minimum(a, cv2.GaussianBlur(cv2.dilate(shape, K).astype(np.float32), (0, 0), 1.5))
    return np.dstack([rgb, (a*255).round().astype(np.uint8)])
lim = none() if LIM == 'none' else reader(['-c:v', 'libvpx-vp9', '-i', LIM], 4)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', FPS, '-i', '-',
                        '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '6M', '-auto-alt-ref', '0', '-row-mt', '1', OUT], stdin=subprocess.PIPE)
n = 0
for r, m, l in zip(reader(['-i', SRC], 3), reader(['-i', MA], 1), lim):
    enc.stdin.write(final(r, m, l).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('кадров', n, '→', OUT)
