"""combine_ma2.py <head.mp4> <ma2-pha.mkv> <head-cut9.webm> <out.webm> [t...]
Вырезка v11: альфа MatAnyone 2 (ткань, волосы, борода), ограниченная формой v5 (head-cut9) с запасом R px.
MatAnyone держит футболку целиком, но крыло кресла считает человеком; форма v5 кресло у бороды уже исключала.
"""
import sys, subprocess, numpy as np, cv2
from PIL import Image
SRC, MA, V9, OUT = sys.argv[1:5]
TEST = [float(x) for x in sys.argv[5:]]
W, H = 1080, 1920; R = 4
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*R+1, 2*R+1))
def reader(args, ch):
    p = subprocess.Popen(['ffmpeg', '-v', 'error'] + args + ['-f', 'rawvideo', '-pix_fmt', {1: 'gray', 3: 'rgb24', 4: 'rgba'}[ch], '-'], stdout=subprocess.PIPE)
    n = W*H*ch
    while True:
        b = p.stdout.read(n)
        if len(b) < n: return
        a = np.frombuffer(b, np.uint8); yield a.reshape(H, W, ch) if ch > 1 else a.reshape(H, W)
def final(rgb, ma, v9):
    shape = (v9[..., 3] > 100).astype(np.uint8)
    lim = cv2.GaussianBlur(cv2.dilate(shape, K).astype(np.float32), (0, 0), 1.5)
    a = np.minimum(ma.astype(np.float32)/255, lim)
    return np.dstack([rgb, (a*255).round().astype(np.uint8)])
it = zip(reader(['-i', SRC], 3), reader(['-i', MA], 1), reader(['-c:v', 'libvpx-vp9', '-i', V9], 4))
if TEST:
    idx = {int(round(t*25)): t for t in TEST}
    for i, (r, m, v) in enumerate(it):
        if i in idx: Image.fromarray(final(r, m, v)).save(OUT.replace('.webm', '_%05.2f.png' % idx[i]))
        if i > max(idx): break
    sys.exit()
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '25', '-i', '-',
                        '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '6M', '-auto-alt-ref', '0', '-row-mt', '1', OUT], stdin=subprocess.PIPE)
n = 0
for r, m, v in it:
    enc.stdin.write(final(r, m, v).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('кадров', n, '→', OUT)
