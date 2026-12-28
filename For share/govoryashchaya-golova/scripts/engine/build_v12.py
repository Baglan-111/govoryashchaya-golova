import os
"""build_v12.py <out_dir> — v11 + фото Даниэлы Амодеи (пресс-кит Anthropic) + звук по всему ролику.
Звук: Stable Audio 3 (sound/sfx), уровни gain-узлом; подложка приглушается под голос полосой громкости.
Фоли — бумага на входе и уходе карточек, глухой штамп; мягкие нарастания на уходах и возвращениях головы.
"""
import sys, os, shutil, json, html, numpy as np, soundfile as sf
OUT = sys.argv[1]; P = os.environ.get('REEL_DIR', os.getcwd()); SRC = os.environ.get('SRC', f'{P}/full/v11'); DUR = float(os.environ.get('DUR', '46.48'))
if os.path.exists(OUT): sys.exit('папка уже есть, не перезаписываю: ' + OUT)
shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns('raw-10m.mp4', 'render.log', '.hyperframes'))
shutil.copytree(f'{P}/sound/sfx', f'{OUT}/media/sfx')
shutil.copy(f'{P}/assets/daniela.jpg', f'{OUT}/media/daniela.jpg')
h = open(f'{OUT}/index.html').read()
old = '<div class="print paper" id="cnp"><div class="nm"><b style="font-size:64px">Даниэла</b><span>Амодеи</span></div><div class="tape"></div></div>'
new = ('<div class="print" id="cnp"><div class="win" style="height:calc(100% - 52px)"><div class="img" id="pni" '
       'style="background-image:url(media/daniela.jpg);background-position:50% 24%"></div></div>'
       '<div class="pcap"><b>Даниэла Амодеи</b><span>Фото: Anthropic, пресс-кит</span></div><div class="tape"></div></div>')
assert h.count(old) == 1; h = h.replace(old, new)
h = h.replace('<audio id="voice" class="clip"', '<audio id="voice" class="clip" data-audio-group="voiceover"')

def chain(*n): return html.escape(json.dumps({"version": 1, "nodes": list(n)}), quote=True)
def gain(db): return {"type": "gain", "id": "n1", "label": "Level", "params": {"gain": db}}
a, sr = sf.read(f'{SRC}/media/voice.wav'); m = a.mean(1) if a.ndim > 1 else a
step = .1; n = int(DUR / step); env = np.array([20*np.log10(np.sqrt((m[int(i*step*sr):int((i+1)*step*sr)]**2).mean()) + 1e-9) for i in range(n)])
talk = env > env.max() - 30; lvl = 0.; duck = []
for i in range(n):
    tgt = -6. if talk[i] else 0.; lvl = tgt if tgt < lvl else min(0., lvl + 1.5); duck.append(lvl)
pts = [{"t": round(i*step, 2), "v": round(10**(d/20), 3)} for i, d in enumerate(duck)]
pts = [p for k, p in enumerate(pts) if k in (0, n-1) or p['v'] != pts[k-1]['v'] or p['v'] != pts[k+1]['v']]
auto = html.escape(json.dumps({"version": 1, "lanes": [{"target": "volume", "points": pts}]}), quote=True)
C = []
def clip(cid, f, t, d, grp, ch, extra=''):
    d = round(min(d, DUR - t), 2)
    C.append(f'<audio id="{cid}" class="clip" src="media/sfx/{f}.wav" data-start="{t}" data-duration="{d}" data-media-start="0" '
             f'data-audio-group="{grp}" data-fx-chain="{ch}"{extra}></audio>')
peak = {"type": "peaking", "id": "n2", "label": "Room for voice", "params": {"frequency": 2000, "gain": -4, "q": 1.2}}
clip('bed', 'bed_long', 0, DUR, 'music', chain(gain(-27.5), peak), f' data-automation="{auto}"')
clip('room', 'room_long', 0, DUR, 'ambience', chain(gain(-45.5)))
for i, t in enumerate([4.86, 5.80, 9.27, 11.49, 17.09, 23.25, 29.55, 31.33, 33.77, 37.0]):
    clip(f'sfx-in{i}', 'paper_in', t, .9, 'sfx', chain(gain(-14)))
for i, t in enumerate([7.31, 10.73, 14.76, 20.44, 25.93, 30.85, 33.52, 36.67, 42.70]):
    clip(f'sfx-out{i}', 'paper_out', t, .8, 'sfx', chain(gain(-19)))
for i, t in enumerate([7.97, 15.65, 28.63, 35.37]):
    clip(f'sfx-stamp{i}', 'stamp', t, .55, 'sfx', chain(gain(-15)))
for i, t in enumerate([4.5, 14.9, 31.1, 42.85]):   # уход/возвращение головы: пик нарастания в середине движения
    clip(f'sfx-riser{i}', 'riser', round(t + .45 - .9, 2), 1.4, 'sfx', chain(gain(-30)))
h = h.replace('</audio>', '</audio>\n' + '\n'.join(C), 1)
open(f'{OUT}/index.html', 'w').write(h); print('ok', OUT, len(C), 'дорожек')
