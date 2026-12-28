import os
"""build_head_variants.py <a|b|c> <out_dir> — варианты положения головы поверх full/v9 + цвет «плёнка ч/б».
a «Камера»: крупный план в хуке, отъезд под карточки, наезд в финале.
b «Уходит и возвращается»: голова уходит вниз на время архивной истории и счётчика, возвращается к Claude и в финал.
c «Портрет на карточке»: голова уменьшается в бумажную карточку справа внизу, в финале выходит в полный кадр.
"""
import sys, os, shutil
V, OUT = sys.argv[1], sys.argv[2]
P = os.environ.get('REEL_DIR', os.getcwd()); SRC = os.environ.get('SRC', f'{P}/full/v9')
if os.path.exists(OUT): sys.exit('папка уже есть, не перезаписываю: ' + OUT)
shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns('raw-10m.mp4', 'render.log'))
shutil.copy(f'{P}/work/grade/head_cut_plenka.webm', f'{OUT}/media/head_cut2.webm')
h = open(f'{OUT}/index.html').read()
old = '#face{filter:grayscale(1) contrast(1.08) brightness(1.03);opacity:0}'
assert h.count(old) == 1; h = h.replace(old, '#face{opacity:0}#sil,#face,#pcard{transform-origin:50% 100%}')
# фото в карточках — та же плёночная кривая, чтобы голова и архив были одним материалом
h = h.replace('filter:grayscale(1) contrast(1.12) brightness(1.02)', 'filter:grayscale(1) contrast(1.18) brightness(1.04)')
E = "ease:'sine.inOut'"
def mv(t, d, **kw):
    props = ','.join(f'{k}:{v}' for k, v in kw.items())
    tg = "['#sil','#face','#pcard']" if V == 'c' else "['#sil','#face']"
    return f"tl.to({tg},{{{props},duration:{d},{E}}},{t});"
J = []
if V == 'a':
    J.append("gsap.set(['#sil','#face'],{scale:1.1,y:110});")
    J += [mv(4.5, 0.9, scale=0.8, y=0), mv(5.4, 9.4, scale=0.83),        # отъезд под карточки + медленный дрейф
          mv(14.9, 0.9, scale=0.9), mv(15.8, 21.0, scale=0.93),
          mv(36.9, 0.8, scale=0.8), mv(37.7, 5.0, scale=0.82),
          mv(42.9, 1.0, scale=1.1, y=110), mv(43.9, 2.58, scale=1.14, y=150)]      # наезд на призыв
elif V == 'b':
    J += [mv(4.5, 0.8, y=760, opacity=0),                             # уходит вниз под архив
          "tl.set(['#sil','#face'],{scale:0.9},5.4);",
          mv(14.9, 0.9, y=0, opacity=1),                              # возвращается к Claude
          mv(31.1, 0.8, y=760, opacity=0),                            # уходит под счётчик и фото
          "tl.set(['#sil','#face'],{scale:1.08},32.0);",
          mv(42.85, 1.0, y=90, opacity=1), mv(43.85, 2.6, scale=1.12, y=135)]
else:  # c
    card = ('<div id="pcard" class="full" style="opacity:0"><div style="position:absolute;left:150px;top:400px;width:780px;height:1540px;'
            'background:#FBFBFB;box-shadow:0 2px 0 #D9D9D9,0 18px 34px rgba(0,0,0,.22)"></div></div>')
    h = h.replace('<video id="sil"', card + '\n<video id="sil"', 1)
    J += ["tl.set('#face',{clipPath:'inset(0px 0px 0px 0px)'},4.4);",
          "tl.set('#pcard',{opacity:0},0);",
          "tl.to('#pcard',{opacity:1,duration:.4,ease:'sine.inOut'},4.5);",
          "tl.to('#face',{clipPath:'inset(420px 170px 0px 170px)',duration:.9,ease:'sine.inOut'},4.5);",
          mv(4.5, 0.9, scale=0.58, x=230, y=-170, rotation=2),
          mv(42.85, 1.0, scale=1.0, x=0, y=0, rotation=0),
          "tl.to('#face',{clipPath:'inset(0px 0px 0px 0px)',duration:1.0,ease:'sine.inOut'},42.85);",
          "tl.to('#pcard',{opacity:0,duration:.6,ease:'sine.inOut'},43.2);",
          mv(43.85, 2.6, scale=1.06, y=70)]
end = 'tl.set({}, {}, 46.48)'
assert h.count(end) == 1; h = h.replace(end, '\n'.join(J) + '\n' + end)
open(f'{OUT}/index.html', 'w').write(h); print('ok', OUT)
