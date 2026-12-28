import os
"""build_sound_probe.py <variant 1|2> <out_dir> — проба звука 0–15 с поверх full/v9.
Звуки: sound/sfx/*.wav (Stable Audio 3, нормированы в пик −1 dBFS), уровни — gain-узлом в data-fx-chain.
v1: тихий фоли (бумага, штамп) + room tone + музыкальная подложка с приглушением под голос.
v2: v1 + два мягких нарастания перед сменой сцен.
"""
import sys, os, shutil, json, html, re, numpy as np, soundfile as sf
V, OUT = int(sys.argv[1]), sys.argv[2]
P = os.environ.get('REEL_DIR', os.getcwd()); SRC = os.environ.get('SRC', f'{P}/full/v9'); DUR = 15
if os.path.exists(OUT): sys.exit('папка уже есть, не перезаписываю: ' + OUT)
shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns('raw-10m.mp4', 'render.log'))
shutil.copytree(f'{P}/sound/sfx', f'{OUT}/media/sfx')
h = open(f'{OUT}/index.html').read()
h = h.replace('data-duration="46.48"', f'data-duration="{DUR}"').replace('tl.set({}, {}, 46.48)', f'tl.set({{}}, {{}}, {DUR})'); assert '46.48' not in h
h = h.replace('<audio id="voice" class="clip"', '<audio id="voice" class="clip" data-audio-group="voiceover"')

def chain(*nodes): return html.escape(json.dumps({"version": 1, "nodes": list(nodes)}), quote=True)
def gain(db, nid='n1'): return {"type": "gain", "id": nid, "label": "Level", "params": {"gain": db}}
def hp(f, nid): return {"type": "highpass", "id": nid, "params": {"frequency": f, "q": 0.707, "poles": "2"}}
def peak(f, g, nid): return {"type": "peaking", "id": nid, "label": "Room for voice", "params": {"frequency": f, "gain": g, "q": 1.2}}

# приглушение подложки под голос: огибающая голоса → полоса громкости (быстрая атака, медленный отпуск)
a, sr = sf.read(f'{SRC}/media/voice.wav'); m = a.mean(1) if a.ndim > 1 else a
step = 0.1; n = int(DUR / step); env = []
for i in range(n):
    s = m[int(i*step*sr): int((i+1)*step*sr)]; env.append(20*np.log10(np.sqrt((s**2).mean()) + 1e-9))
env = np.array(env); talk = env > env.max() - 30
duck = np.zeros(n); lvl = 0.0
for i in range(n):
    tgt = -6.0 if talk[i] else 0.0
    lvl = tgt if tgt < lvl else min(0.0, lvl + 1.5)   # атака сразу, отпуск 1,5 dB на 0,1 с
    duck[i] = lvl
pts = [{"t": round(i*step, 2), "v": round(10**(duck[i]/20), 3)} for i in range(n)]
pts = [p for k, p in enumerate(pts) if k == 0 or k == n-1 or p['v'] != pts[k-1]['v'] or p['v'] != pts[min(k+1, n-1)]['v']]
auto = html.escape(json.dumps({"version": 1, "lanes": [{"target": "volume", "points": pts}]}), quote=True)

clips = []
def clip(cid, f, t, dur, grp, ch, extra=''):
    clips.append(f'<audio id="{cid}" class="clip" src="media/sfx/{f}.wav" data-start="{t}" data-duration="{dur}" data-media-start="0" '
                 f'data-audio-group="{grp}" data-fx-chain="{ch}"{extra}></audio>')
clip('bed', 'bed', 0, DUR, 'music', chain(gain(-30), peak(2000, -4, 'n2'), hp(60, 'n3')), f' data-automation="{auto}"')
clip('room', 'room', 0, DUR, 'ambience', chain(gain(-48)))
for i, t in enumerate([4.86, 5.80, 9.27, 11.49]): clip(f'sfx-paper-in{i}', 'paper_in', t, 0.9, 'sfx', chain(gain(-14)))
for i, t in enumerate([7.31, 10.73, 14.10]): clip(f'sfx-paper-out{i}', 'paper_out', t, 0.8 if t < 14 else 0.8, 'sfx', chain(gain(-19)))
clip('sfx-stamp', 'stamp', 7.97, 0.55, 'sfx', chain(gain(-15)))
if V == 2:
    for i, hit in enumerate([4.86, 14.86]):
        t0 = round(hit - 0.9, 2); d = round(min(1.4, DUR - t0), 2)
        clip(f'sfx-riser{i}', 'riser', t0, d, 'sfx', chain(gain(-29)))
h = h.replace('</audio>', '</audio>\n' + '\n'.join(clips), 1)
open(f'{OUT}/index.html', 'w').write(h)
print('ok', OUT, len(clips), 'дорожек; точек приглушения', len(pts))
