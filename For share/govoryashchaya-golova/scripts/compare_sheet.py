"""compare_sheet.py <out.png> <t1,t2,...> <подпись1>=<cut1.webm> [<подпись2>=<cut2.webm> ...] [--crop x0,y0,x1,y1]
Лист сравнения вырезок на светлом фоне (#F2F2F2, как в рилсе): строки — секунды, столбцы — версии.
Вырезка .webm (VP9 с альфой) или пара «src.mp4+pha.mkv» через плюс: подпись=src.mp4+pha.mkv.
По умолчанию кадр обрезается на зону плеч и бороды 1080×1920: x 100–980, y 950–1550.
"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
args = sys.argv[1:]
crop = (100, 950, 980, 1550)
if '--crop' in args:
    k = args.index('--crop'); crop = tuple(int(v) for v in args[k+1].split(',')); del args[k:k+2]
OUT, TS = args[0], [float(t) for t in args[1].split(',')]
COLS = [a.split('=', 1) for a in args[2:]]
BG = np.array([242, 242, 242], float)
def raw(a):
    return subprocess.run(['ffmpeg', '-v', 'error'] + a + ['-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True).stdout
def size(p):
    s = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p],
                       capture_output=True, text=True).stdout.strip().split(',')
    return int(s[0]), int(s[1])
def frame(spec, t):
    if '+' in spec:
        src, pha = spec.split('+'); W, H = size(src)
        c = np.frombuffer(raw(['-ss', str(t), '-i', src]), np.uint8).reshape(H, W, 4)[..., :3].astype(float)
        al = np.frombuffer(raw(['-ss', str(t), '-i', pha]), np.uint8).reshape(H, W, 4)[..., :1].astype(float)/255
    else:
        W, H = size(spec)
        a = np.frombuffer(raw(['-c:v', 'libvpx-vp9', '-ss', str(t), '-i', spec]), np.uint8).reshape(H, W, 4).astype(float)
        c, al = a[..., :3], a[..., 3:]/255
    x0, y0, x1, y1 = crop
    return Image.fromarray((c*al + BG*(1-al))[y0:y1, x0:x1].clip(0, 255).astype(np.uint8))
cw = 440; ch = int(cw*(crop[3]-crop[1])/(crop[2]-crop[0]))
try: f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 26)
except OSError: f = ImageFont.load_default()
S = Image.new('RGB', (90 + len(COLS)*(cw+10), 50 + len(TS)*(ch+10)), 'white'); d = ImageDraw.Draw(S)
for j, (name, _) in enumerate(COLS): d.text((90 + j*(cw+10) + 20, 12), name, fill='black', font=f)
for i, t in enumerate(TS):
    d.text((8, 50 + i*(ch+10) + ch//2 - 13), f'{t:g} с', fill='black', font=f)
    for j, (_, spec) in enumerate(COLS):
        S.paste(frame(spec, t).resize((cw, ch)), (90 + j*(cw+10), 50 + i*(ch+10)))
S.save(OUT); print(S.size, '→', OUT)
