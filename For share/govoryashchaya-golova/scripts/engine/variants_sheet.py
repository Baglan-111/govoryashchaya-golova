#!/usr/bin/env python3
"""variants_sheet.py <out.png> <t1,t2,…> "<подпись>"=<video.mp4> …: лист для выбора варианта монтажа.
Столбец на вариант, строка на момент времени, подпись над столбцом. Пример:
  python3 variants_sheet.py out/varianty-stil.png 1,3 "1 коллаж"=out/probe-1-collage-x.mp4 "2 mono"=out/probe-2-mono-x.mp4"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

out, times = sys.argv[1], [float(t) for t in sys.argv[2].split(',')]
items = [a.split('=', 1) for a in sys.argv[3:]]
if not items:
    sys.exit(__doc__)
CW, CH, PAD, TOP = 360, 640, 16, 70
here = os.path.dirname(os.path.abspath(__file__))
font = None
for f in (os.environ.get('GG_ASSETS', ''), os.path.join(here, '..', '..', 'assets'), os.path.expanduser('~/.claude/skills/govoryashchaya-golova/assets')):
    p = os.path.join(f, 'fonts', 'Montserrat-700.ttf')
    if os.path.exists(p):
        font = ImageFont.truetype(p, 30); break
font = font or ImageFont.load_default()
sheet = Image.new('RGB', (PAD + len(items) * (CW + PAD), TOP + len(times) * (CH + PAD)), '#FFFFFF')
d = ImageDraw.Draw(sheet)
with tempfile.TemporaryDirectory() as tmp:
    for c, (label, video) in enumerate(items):
        x = PAD + c * (CW + PAD)
        d.text((x, 20), label, fill='#111111', font=font)
        for r, t in enumerate(times):
            png = os.path.join(tmp, f'{c}_{r}.png')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', video, '-frames:v', '1', '-vf', f'scale={CW}:{CH}', png], check=True)
            sheet.paste(Image.open(png), (x, TOP + r * (CH + PAD)))
sheet.save(out); print('ok', out)
