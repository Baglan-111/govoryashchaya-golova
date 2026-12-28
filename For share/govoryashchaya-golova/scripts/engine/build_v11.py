import os
"""build_v11.py <out_dir> — вариант B (v10b) + перекомпоновка графики, пока головы нет в кадре.
Карточки, кольца, стрелки и штампы (#back, #ink, #fg) крупнее в 1,2 раза и опускаются к центру кадра
на 4,5–15 с и 31,1–42,85 с, синхронно с уходом головы; при её возвращении встают на место.
"""
import sys, os, shutil
OUT = sys.argv[1]; P = os.environ.get('REEL_DIR', os.getcwd()); SRC = os.environ.get('SRC', f'{P}/full/v10b')
if os.path.exists(OUT): sys.exit('папка уже есть, не перезаписываю: ' + OUT)
shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns('raw-10m.mp4', 'render.log', '.hyperframes'))
h = open(f'{OUT}/index.html').read()
a, b = '<div class="stamp" id="st21"', '<div id="cur">'
assert h.count(a) == 1 and h.count(b) == 1 and h.index(a) < h.index(b)
h = h.replace(a, '<div id="fg" style="position:absolute;inset:0">' + a, 1).replace(b, '</div>' + b, 1)
G = "['#back','#ink','#fg']"; E = "ease:'sine.inOut'"
J = [f"gsap.set({G},{{transformOrigin:'540px 750px'}});",
     f"tl.to({G},{{scale:1.1,x:50,y:220,duration:0.9,{E}}},4.5);",
     f"tl.to({G},{{scale:1,x:0,y:0,duration:0.9,{E}}},14.9);",
     f"tl.to({G},{{scale:1.1,x:60,y:200,duration:0.8,{E}}},31.1);",
     f"tl.to({G},{{scale:1,x:0,y:0,duration:1.0,{E}}},42.85);"]
end = 'tl.set({}, {}, 46.48)'
assert h.count(end) == 1; h = h.replace(end, '\n'.join(J) + '\n' + end)
open(f'{OUT}/index.html', 'w').write(h); print('ok', OUT)
