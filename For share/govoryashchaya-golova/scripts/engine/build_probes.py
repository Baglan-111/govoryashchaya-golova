import os
#!/usr/bin/env python3
"""build_probes.py <spec.json> <style> <out_dir>: 5-секундная проба стиля монтажа с двойником (HyperFrames).

style: collage (3D-коллаж B3D, стиль по умолчанию) | mono (mono-typewriter) | face (expert-face) | split (сплит).
spec.json делает tools/make_spec.py: слова сценария с временем по Whisper, предложения, центр лица в рендере, пути к медиа.
Правила автора для всех проб: без курсива, без пружин (только ease in-out), без звуков на склейках, шрифты только с Mac
через local(); плашки ниже 250 px, справа 140 px свободно, низ ниже 1520 px не занят."""
import html, json, re, shutil, sys
from pathlib import Path

SPEC, STYLE, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
S = json.load(open(SPEC)); DUR = S['dur']; M = S['media']; W = S['words']; SENT = S['sent']
CX, CY, FW = S['face']
def _assets():
    """Папка assets скилла: рядом со скриптом (движок), из GG_ASSETS или из установленного скилла (копия в tools/ ролика)."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')
    for c in (os.environ.get('GG_ASSETS'), here, os.path.expanduser('~/.claude/skills/govoryashchaya-golova/assets'),
              os.path.expanduser('~/.claude/skills/govoryashchaya-golova/assets')):
        if c and os.path.isdir(c):
            return c
    sys.exit('нет папки assets скилла: задай GG_ASSETS=<путь к assets>')
GSAP = os.path.join(_assets(), 'gsap.min.js')
e = html.escape
clean = lambda t: re.sub(r'[.,:;!?«»]', '', t)
latin = lambda t: bool(re.search('[A-Za-z]', t))
low = lambda t: t if latin(t) else t.lower()          # ChatGPT, Claude — как пишутся; русские слова строчными
r3 = lambda x: round(x, 3)


def pose(sc, X, Y):
    """Рендер 1080×1920 с началом координат в левом верхнем углу: центр лица в точку (X, Y) экрана при масштабе sc."""
    return {'scale': sc, 'x': round(X - sc * CX, 1), 'y': round(Y - sc * CY, 1)}


def js_obj(d):
    return '{' + ','.join(f'{k}:{json.dumps(v)}' for k, v in d.items()) + '}'


def lines_of(si):
    """Предложение → (строка 1, строка 2): во второй строке два последних слова (одно, если слов меньше четырёх)."""
    a, b = SENT[si]; n = b - a
    if n == 1:
        return [], [a]
    k = 2 if n >= 4 else 1
    return list(range(a, b - k)), list(range(b - k, b))


def find(word):
    return next((i for i, w in enumerate(W) if clean(w['t']).lower() == word), None)


def vid(id_, src, track, cls='full', style=''):
    st = f' style="{style}"' if style else ''
    return (f'<video id="{id_}" class="{cls}" src="media/{src}" data-start="0" data-duration="{DUR}" data-media-start="0" '
            f'data-track-index="{track}" muted playsinline{st}></video>')


FONTS = """@font-face{font-family:'SF';font-weight:800;src:local('SFProDisplay-Heavy'),local('SF Pro Display Heavy');}
@font-face{font-family:'SF';font-weight:700;src:local('SFProDisplay-Bold'),local('SF Pro Display Bold');}
@font-face{font-family:'AV';font-weight:400;src:local('AvenirNext-Regular'),local('Avenir Next Regular');}
@font-face{font-family:'AV';font-weight:500;src:local('AvenirNext-Medium'),local('Avenir Next Medium');}
@font-face{font-family:'AV';font-weight:700;src:local('AvenirNext-Bold'),local('Avenir Next Bold');}
html,body{margin:0}#root{position:relative;width:1080px;height:1920px;overflow:hidden}
.full{position:absolute;left:0;top:0;width:1080px;height:1920px}.pose{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0}
"""
COMMON_JS = """function box(el){ const r = el.getBoundingClientRect(), o = document.getElementById('root').getBoundingClientRect(), k = o.width / 1080;
  return {x:(r.left - o.left) / k, y:(r.top - o.top) / k, w:r.width / k, h:r.height / k}; }
function fit(sel, maxw){ document.querySelectorAll(sel).forEach(el => { const w = box(el).w;
  if (w > maxw) el.style.fontSize = (parseFloat(getComputedStyle(el).fontSize) * maxw / w).toFixed(1) + 'px'; }); }
"""


def page(title, bg, css, body, js, media):
    doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=1080, height=1920">
<title>{e(title)}</title><script src="vendor/gsap.min.js"></script><style>{FONTS}html,body,#root{{background:{bg}}}{css}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{DUR}">
{body}
<audio id="voice" class="clip" src="media/voice.wav" data-start="0" data-duration="{DUR}" data-volume="1"></audio>
</div><script>
window.__timelines = window.__timelines || {{}};
let tl;
{COMMON_JS}
{js}
document.fonts.ready.then(() => {{ tl = gsap.timeline({{paused:true}}); build(); tl.set({{}}, {{}}, {DUR}); window.__timelines["main"] = tl; }});
</script></body></html>"""
    (OUT / 'media').mkdir(parents=True, exist_ok=True); (OUT / 'vendor').mkdir(exist_ok=True)
    shutil.copy(GSAP, OUT / 'vendor' / 'gsap.min.js')
    for src, dst in media:
        if not (OUT / 'media' / dst).exists() or (OUT / 'media' / dst).stat().st_size != Path(src).stat().st_size:
            shutil.copy(src, OUT / 'media' / dst)
    shutil.copy(M['voice'], OUT / 'media' / 'voice.wav')
    (OUT / 'index.html').write_text(doc)
    print('ok', OUT / 'index.html')


# ---------------------------------------------------------------- 1. 3D-коллаж (B3D)
def collage():
    PAPER, INK, ACC, FACE, EDGE = '#EDE3D1', '#2A2520', '#E8590C', '#FBF7EE', '#CBBFA8'
    ART = [('ракета', [('M100 20 C130 50, 134 100, 124 140 L76 140 C66 100, 70 50, 100 20 Z', INK), ('M100 66 a12 12 0 1 1 -0.1 0', INK),
                       ('M76 112 L52 150 L78 140 M124 112 L148 150 L122 140', INK), ('M86 148 C88 170, 100 186, 100 190 C100 186, 112 170, 114 148', ACC)]),
           ('замок', [('M64 94 L64 66 C64 28, 136 28, 136 66 L136 94', INK), ('M42 94 L158 94 L158 178 L42 178 Z', INK),
                      ('M100 122 a11 11 0 1 1 -0.1 0 M100 133 L100 154', ACC)]),
           ('двое', [('M70 58 a22 22 0 1 1 -0.1 0 M34 170 C36 120, 104 120, 106 170', INK), ('M134 70 a20 20 0 1 1 -0.1 0 M100 176 C102 130, 166 130, 168 176', ACC)])]
    P = pose(1.25, 540, 880)
    css = f""".grain{{background-color:{PAPER}}}
#zoom{{position:absolute;inset:0;transform-origin:540px 820px}}#stage{{position:absolute;inset:0;perspective:1800px;perspective-origin:50% 42%}}
#world{{position:absolute;inset:0;transform-style:preserve-3d;transform-origin:50% 50% -300px}}.sheet{{position:absolute;transform-style:preserve-3d}}
#headwrap{{position:absolute;inset:0;filter:drop-shadow(7px 0 0 {FACE}) drop-shadow(-7px 0 0 {FACE}) drop-shadow(0 -7px 0 {FACE}) drop-shadow(0 7px 0 {FACE})
 drop-shadow(0 5px 0 {EDGE}) drop-shadow(0 26px 30px rgba(42,37,32,.30))}}#headwrap video{{filter:saturate(.92) sepia(.08) contrast(1.02)}}
.card{{position:absolute;background:{FACE};box-shadow:0 5px 0 {EDGE},0 24px 40px rgba(42,37,32,.22);border-radius:3px;opacity:0}}
.strip{{position:absolute;left:540px;top:268px;padding:12px 38px 18px;background:{FACE};color:{INK};font:800 92px/.95 SF;letter-spacing:-.02em;
white-space:nowrap;transform-origin:50% 0;box-shadow:0 5px 0 {EDGE},0 16px 26px rgba(42,37,32,.22);opacity:0}}
svg.ink{{position:absolute;overflow:visible}}svg.ink path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
.cap{{position:absolute;left:60px;right:60px;top:1330px;display:flex;justify-content:center;opacity:0}}
.cap div{{font:700 54px/1.2 SF;color:#fff;text-align:center;padding:16px 30px;border-radius:26px;background:rgba(42,37,32,.55);
backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}}
#vign{{position:absolute;left:0;right:0;top:1560px;height:360px;background:linear-gradient(to bottom,rgba(20,12,8,0),rgba(20,12,8,.45) 60%,rgba(20,12,8,.7))}}"""
    body, js = [], []
    body.append('<div id="zoom"><div id="stage"><div id="world">'
                '<div class="sheet" style="left:-420px;top:-700px;width:1920px;height:3300px;transform:translateZ(-700px);background:url(media/study.jpg) center/cover;filter:brightness(.88)"></div>'
                f'<div id="headsheet" class="sheet pose"><div id="headwrap">{vid("cut", "head_cut.webm", 1)}</div></div>'
                '</div></div></div><div id="vign"></div>')
    js.append(f"tl.set('#headsheet',{js_obj(P)},0);")
    js.append(f"tl.fromTo('#world',{{rotationY:-1,rotationX:.5,z:0}},{{rotationY:1,rotationX:-.5,z:12,duration:{DUR},ease:'sine.inOut'}},0);")

    def brush(sid, parts, x, y, size, t, dur, width=10, h=None, vb=(200, 200)):
        sc = size / vb[0]; h = h or size
        paths = ''.join(f'<path id="{sid}p{j}" d="{d}" stroke="{c}" stroke-width="{width / sc:.1f}" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" opacity="0"/>'
                        for j, (d, c) in enumerate(parts))
        body.append(f'<svg id="{sid}" class="ink" style="left:{x}px;top:{y}px;width:{size}px;height:{h}px" viewBox="0 0 {vb[0]} {vb[1]}">{paths}'
                    f'<circle id="{sid}tip" r="{width * .75 / sc:.1f}" fill="{INK}" opacity="0"/></svg>')
        seg = (dur - .1 * (len(parts) - 1)) / len(parts); at = t
        for j, (d, c) in enumerate(parts):
            js.append(f"drawPart('#{sid}p{j}','#{sid}tip','{c}',{width / sc:.2f},{at:.3f},{seg:.3f});"); at += seg + .1
        return at

    for si, (a, b) in enumerate(SENT):
        t0 = max(0, W[a]['s'] - .15); t1 = W[SENT[si + 1][0]]['s'] - .15 if si + 1 < len(SENT) else DUR + 1
        l1, l2 = lines_of(si); key = b - 1
        txt = ' '.join(clean(W[i]['t']) for i in l2); tilt = (-2.5, 2, -2)[si % 3]
        ti = 0 if si == 0 else max(0, W[l2[0]]['s'] - .15); to = t1 - .25   # хук на экране с первого кадра
        body.append(f'<div id="st{si}" class="strip" style="translate:-50% 0;rotate:{tilt}deg">{e(txt)}</div>')
        js.append(f"tl.fromTo('#st{si}',{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:.3,ease:'power2.inOut'}},{r3(ti)});")
        # подчёркивание кистью под полоской в момент ключевого слова; длина — по реальной ширине полоски (JS ниже)
        body.append(f'<svg id="u{si}" class="ink" style="left:0;top:0;width:1080px;height:1920px" viewBox="0 0 1080 1920">'
                    f'<path id="u{si}p0" d="" stroke="{ACC}" stroke-width="9" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" opacity="0"/>'
                    f'<circle id="u{si}tip" r="7" fill="{INK}" opacity="0"/></svg>')
        ka, kb = W[key]['s'], W[key]['e']
        js.append(f"underline({si});drawPart('#u{si}p0','#u{si}tip','{ACC}',9,{r3(ka)},{r3(max(.4, kb - ka + .15))});")
        if t1 < DUR:
            js.append(f"tl.to(['#st{si}','#u{si}'],{{opacity:0,y:-16,duration:.22,ease:'power2.inOut'}},{r3(to)});")
        # карточка с рисунком кистью слева от головы
        size, x, y = 210, 34, 440
        name, parts = ART[si % len(ART)]
        td = t0 + .2
        body.append(f'<div id="k{si}" class="card" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;rotate:{(-4, 3)[si % 2]}deg"></div>')
        js.append(f"tl.fromTo('#k{si}',{{opacity:0,z:-500,rotationY:{(-28, 28)[si % 2]},transformPerspective:1800}},{{opacity:1,z:0,rotationY:0,duration:.35,ease:'power2.out'}},{r3(td)});")
        end = brush(f'a{si}', parts, x + 22, y + 22, size - 44, td, min(1.8, max(1.0, (min(t1, DUR) - t0) * .6)), 9)
        if t1 < DUR:
            js.append(f"tl.to(['#a{si}','#k{si}'],{{opacity:0,scale:.9,duration:.22,ease:'power2.in'}},{r3(max(to, end + .1))});")
        # субтитр предложением, непрочитанные слова на 50 %
        spans = ''.join(f'<span id="w{i}" style="opacity:.5">{e(W[i]["t"])}</span> ' for i in range(a, b))
        body.append(f'<div id="c{si}" class="cap"><div>{spans.strip()}</div></div>')
        if si == 0:
            js.append(f"tl.set('#c{si}',{{opacity:1}},0);")
        else:
            js.append(f"tl.fromTo('#c{si}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.2,ease:'power2.inOut'}},{r3(max(0, W[a]['s'] - .05))});")
        if t1 < DUR:
            js.append(f"tl.to('#c{si}',{{opacity:0,duration:.12,ease:'none'}},{r3(t1 + .05)});")
        for i in range(a, b):
            js.append(f"tl.to('#w{i}',{{opacity:1,duration:.12,ease:'none'}},{r3(W[i]['s'])});")
        # плавный наезд на ключевом слове
        js.append(f"tl.to('#zoom',{{scale:1.06,duration:.6,ease:'power2.inOut'}},{r3(max(0, ka - .2))});")
        if t1 < DUR:
            js.append(f"tl.to('#zoom',{{scale:1,duration:.6,ease:'power2.inOut'}},{r3(max(ka + .6, t1 - .5))});")
    fn = """function drawPart(sel, tipSel, color, w, at, dur){
  const p = document.querySelector(sel), tip = document.querySelector(tipSel), L = p.getTotalLength(), o = {k:0};
  tl.to(o, {k:1, duration:dur, ease:'power2.inOut', onUpdate(){
      const k = o.k; p.setAttribute('stroke-dashoffset', 1 - k); p.setAttribute('opacity', k > 0.002 ? 1 : 0);
      p.setAttribute('stroke-width', (w * (k < .5 ? .45 + 1.1 * k : 1 - .8 * (k - .5))).toFixed(2));
      const q = p.getPointAtLength(L * k); tip.setAttribute('cx', q.x); tip.setAttribute('cy', q.y);
      tip.setAttribute('fill', color); tip.setAttribute('opacity', k > 0 && k < 1 ? .9 : 0); } }, at);
}
function underline(i){ const b = box(document.getElementById('st' + i)), y = b.y + b.h + 26, x0 = b.x + 30, x1 = b.x + b.w - 30, m = (x0 + x1) / 2;
  document.getElementById('u' + i + 'p0').setAttribute('d', `M ${x0} ${y + 4} C ${(x0 + m) / 2} ${y + 16}, ${(m + x1) / 2} ${y - 8}, ${x1} ${y}`); }
"""
    js_full = fn + "function build(){\nfit('.strip', 800);\n" + '\n'.join(js) + '\n}'
    page('Проба 1 — 3D-коллаж', '#2a1a10', css, '\n'.join(body), js_full,
         [(M['cut'], 'head_cut.webm'), (M['study'], 'study.jpg')])


# ---------------------------------------------------------------- 2. mono-typewriter
def mono():
    RED, INK, BG = '#E3201B', '#000000', '#F2F2F2'
    P0, P1 = pose(1.5, 540, 1250), pose(1.0, 540, 1190)
    body, js, cur, hl, letters = [], [], [], [], {}
    n = 0
    for si, (a, b) in enumerate(SENT):
        letters[si] = []
        l1, l2 = lines_of(si)
        for li, (fs, top, idx) in enumerate(((78, 352, l1), (120, 446, l2))):
            if not idx:
                continue
            spans = []
            for wi, i in enumerate(idx):
                text = clean(W[i]['t']); s, en = W[i]['s'], W[i]['e']; step = (en - s) / max(1, len(text))
                ws = []
                for k, ch in enumerate(text):
                    lid = f'L{n}'; n += 1; t = r3(s + k * step)
                    letters[si].append((lid, t)); cur.append((t, lid, 1)); hl.append((t, lid))
                    ws.append(f'<span id="{lid}" class="ch">{e(ch)}</span>')
                hl.append((r3(en + .04), ''))
                spans.append((f'<b class="kw">' + ''.join(ws) + '</b>') if i == b - 1 else ''.join(ws))
            body.append(f'<div class="ln t{si}" id="T{si}_{li}" style="top:{top}px;font-size:{fs}px">{"<span class=sp> </span>".join(spans)}</div>')

    def blink(t0, t1, lid):
        t = t0 + .4; vis = 0
        while t < t1 - .05:
            cur.append((r3(t), lid, vis)); vis ^= 1; t += .4
        cur.append((r3(t1 - .02), lid, 1))

    key0 = SENT[0][1] - 1
    DOT_T = r3(W[key0]['e'] + .02)
    for si in range(len(SENT)):
        L = letters[si]; t_end = max(t for _, t in L); last = L[-1][0]
        if si + 1 < len(SENT):
            nxt = W[SENT[si + 1][0]]['s']
            t0 = r3(min(max(DOT_T + .05, nxt - .25), nxt - .22) if si == 0 else nxt - .3)   # уход кончается до первой буквы следующего титра
            blink(t_end, t0, last); cur.append((t0, '', 0))
            if si == 0:
                js.append(f"tl.to('.t{si}',{{opacity:0,duration:.18,ease:'power2.inOut'}},{t0});")
            else:
                js.append(f"tl.to('.t{si}',{{x:-90,opacity:0,filter:'blur(14px)',duration:.3,ease:'power2.in'}},{t0});")
        else:
            blink(t_end, DUR, last)
        for lid, t in L:
            js.append(f"tl.set('#{lid}',{{opacity:1}},{t});")
    cur.sort(key=lambda x: x[0]); hl.sort(key=lambda x: x[0])
    # силуэт крупно → уменьшается, пока печатается ключевое слово → красная точка раскрывает лицо в ч/б
    js.append(f"tl.set('#person',{js_obj(P0)},0);")
    js.append(f"tl.to('#person',{{...{js_obj(P1)},duration:.6,ease:'power2.inOut'}},{r3(max(.3, W[key0]['s'] - .1))});")
    js.append(f"tl.fromTo('#face',{{clipPath:'circle(16px at {CX}px {CY}px)'}},{{clipPath:'circle(1500px at {CX}px {CY}px)',duration:.7,ease:'expo.inOut'}},{r3(DOT_T + .48)});")
    js.append(f"tl.set('#face',{{opacity:1}},{r3(DOT_T + .48)});")
    js.append(f"tl.set('#sil',{{opacity:0}},{r3(DOT_T + 1.2)});")
    js.append("tl.fromTo('#grid',{opacity:1},{opacity:0,duration:.6,ease:'power1.in'},.05);")
    k_on = W[key0]['s']
    js.append(f"tl.fromTo('.gl',{{scaleX:0}},{{scaleX:1,duration:.25,ease:'power2.out'}},{r3(k_on)});")
    js.append(f"tl.fromTo('.gv',{{scaleY:0}},{{scaleY:1,duration:.25,ease:'power2.out'}},{r3(k_on + .05)});")
    js.append(f"tl.fromTo('.glab',{{opacity:0}},{{opacity:1,duration:.15}},{r3(k_on + .13)});")
    js.append(f"tl.to('#guides',{{opacity:0,duration:.2}},{r3(min(DOT_T - .05, k_on + .9))});")
    sq = f"""{{ const kw = document.querySelector('.t{len(SENT) - 1} b'), b = box(kw), y = b.y + b.h * .98, w = b.w * .9;
  let d = `M0 6`; for (let x = 0; x <= w; x += 14) d += ` Q${{x + 7}} ${{(x / 14) % 2 ? 12 : 0}} ${{x + 14}} 6`;
  document.getElementById('sq').setAttribute('d', d); gsap.set('#squig', {{x:b.x, y:y, width:w, height:14}});
  tl.to('#sq', {{attr:{{'stroke-dashoffset':0}}, duration:.3, ease:'power2.inOut'}}, {r3(W[SENT[-1][1] - 1]['e'] + .08)}); }}""" if len(SENT) > 1 else ''
    css = f"""#root{{font-family:AV}}#sil{{filter:brightness(0)}}#face{{filter:grayscale(1) contrast(1.08) brightness(1.03);opacity:0}}
#vign{{position:absolute;inset:0;background:linear-gradient(to bottom,rgba(154,154,154,.55),rgba(154,154,154,0) 20%,rgba(154,154,154,0) 74%,rgba(154,154,154,.7))}}
#grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(120,120,120,.22) 1px,transparent 1px),linear-gradient(90deg,rgba(120,120,120,.22) 1px,transparent 1px);background-size:108px 108px}}
.ln{{position:absolute;left:0;right:0;text-align:center;white-space:pre;line-height:1;font-weight:400;letter-spacing:-.01em;color:{INK}}}
.ln b{{font-weight:700}}.ch{{opacity:0}}
#hl{{position:absolute;left:0;top:0;width:10px;height:10px;transform-origin:0 0;background:rgba(227,32,27,.3);opacity:0}}
#cur{{position:absolute;left:0;top:0;width:6px;height:10px;transform-origin:0 0;background:{RED};opacity:0}}
#guides .gl{{position:absolute;left:0;top:0;height:2px;background:#8A8A8A;transform-origin:0 50%}}
#guides .gv{{position:absolute;left:0;top:0;width:2px;background:#8A8A8A;transform-origin:50% 0}}
#guides .glab{{position:absolute;left:0;top:0;font:500 26px/1 Menlo,monospace;color:#A0A0A0}}
#dot{{position:absolute;left:0;top:0;width:30px;height:30px;margin:-15px 0 0 -15px;border-radius:50%;background:{RED};opacity:0}}
#squig{{position:absolute;left:0;top:0;overflow:visible}}"""
    body_html = (f'<div id="person" class="pose">{vid("sil", "head_cut.webm", 1)}{vid("face", "head_cut2.webm", 2)}</div>'
                 '<div id="vign"></div><div id="grid"></div>'
                 '<div id="guides"><div class="gl" id="g1"></div><div class="gl" id="g2"></div><div class="gv" id="g3"></div><div class="gv" id="g4"></div><div class="glab" id="g5"></div></div>'
                 '<div id="hl"></div>' + '\n'.join(body) +
                 f'<div id="cur"></div><div id="dot"></div><svg id="squig" width="10" height="10"><path id="sq" fill="none" stroke="{RED}" stroke-width="6" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/></svg>')
    P1X, P1Y = 540, 1190
    js_full = f"""const CUR = {json.dumps(cur)}, HL = {json.dumps(hl)};
function fs(el){{ return parseFloat(getComputedStyle(el.closest('.ln')).fontSize); }}
function build(){{
fit('.ln', 900);
for (const [t, id, v] of CUR) {{
  if (!id) {{ tl.set('#cur', {{opacity:0}}, t); continue; }}
  const el = document.getElementById(id), b = box(el), f = fs(el), h = f * .86;
  tl.set('#cur', {{x:b.x + b.w + 4, y:b.y + (b.h - h) / 2 + f * .04, scaleY:h / 10, opacity:v}}, t);
}}
for (const [t, id] of HL) {{
  if (!id) {{ tl.set('#hl', {{opacity:0}}, t); continue; }}
  const el = document.getElementById(id), b = box(el);
  tl.set('#hl', {{x:b.x - 2, y:b.y + b.h * .12, scaleX:(b.w + 4) / 10, scaleY:b.h * .8 / 10, opacity:1}}, t);
}}
{{ const kw = document.querySelector('.t0 b'), b = box(kw), top = b.y + b.h * .16, base = b.y + b.h * .86;
  gsap.set('#g1', {{x:120, y:top, width:840}}); gsap.set('#g2', {{x:120, y:base, width:840}});
  gsap.set('#g3', {{x:b.x, y:top - 70, height:base - top + 140}}); gsap.set('#g4', {{x:b.x + b.w, y:top - 70, height:base - top + 140}});
  const g5 = document.getElementById('g5'); g5.textContent = Math.round(b.w) + 'px'; gsap.set(g5, {{x:b.x + b.w / 2 - 50, y:top - 58}}); }}
{{ const kw = document.querySelector('.t0 b'), b = box(kw), dx = b.x + b.w + 22, dy = b.y + b.h * .78;
  tl.set('#dot', {{x:dx, y:dy, scale:0, opacity:1}}, {DOT_T});
  tl.to('#dot', {{scale:1, duration:.14, ease:'power2.out'}}, {DOT_T});
  tl.to('#dot', {{x:{P1X}, y:{P1Y}, scale:1.3, duration:.32, ease:'power2.inOut'}}, {r3(DOT_T + .16)});
  tl.to('#dot', {{opacity:0, duration:.15}}, {r3(DOT_T + .55)}); }}
{sq}
{chr(10).join(js)}
}}"""
    page('Проба 2 — mono-typewriter', BG, css, body_html, js_full, [(M['cut'], 'head_cut.webm'), (M['cut'], 'head_cut2.webm')])


# ---------------------------------------------------------------- 3. expert-face
def face():
    ACC, INK = '#E8590C', '#161412'
    PA, PB = pose(1.1, 540, 1060), pose(1.25, 540, 900)
    CAP_A, CAP_B = 1440, 1340          # центр слова на груди: ниже подбородка при каждой крупности
    body, js = [], []
    js.append(f"tl.set('.pose',{js_obj(PA)},0);")
    a, b = SENT[0]; n = b - a
    stack = ([list(range(a, b - 2)), [b - 2]] if n >= 3 else [[a]]) if n >= 2 else []   # 07.12: третья строка пряталась за головой
    chest0 = [b - 1]
    sty = [(120, INK, 300), (230, ACC, 436)]
    for li, idx in enumerate(stack):
        if not idx:
            continue
        fs, col, top = sty[li]
        sp = ' '.join(f'<span id="s{i}" class="sw">{e(clean(W[i]["t"]))}</span>' for i in idx)
        body.append(f'<div class="stk" style="top:{top}px;font-size:{fs}px;color:{col}">{sp}</div>')
        for i in idx:
            js.append(f"tl.fromTo('#s{i}',{{opacity:0,y:24,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.22,ease:'power2.out'}},{r3(max(0, W[i]['s'] - .04))});")
    if len(SENT) > 1:
        t_sw = W[SENT[1][0]]['s']
        js.append(f"tl.to('.stk',{{opacity:0,filter:'blur(10px)',duration:.25,ease:'power2.in'}},{r3(t_sw - .2)});")
        js.append(f"tl.to('.pose',{{...{js_obj(PB)},duration:.35,ease:'power2.inOut'}},{r3(t_sw - .15)});")
    caps = []                       # (индекс слова, центр y, кегль, цвет, ч/б)
    for i in chest0:
        caps.append((i, CAP_A, 112, '#fff', False))
    for si in range(1, len(SENT)):
        a2, b2 = SENT[si]
        for i in range(a2, b2):
            k = i == b2 - 1
            caps.append((i, CAP_B, 132 if k else 104, ACC if k else '#fff', k))
    for j, (i, y, fs, col, bw) in enumerate(caps):
        t_in = max(0, W[i]['s'] - .03); t_out = caps[j + 1] and W[caps[j + 1][0]]['s'] - .03 if j + 1 < len(caps) else None
        body.append(f'<div id="c{i}" class="cw" style="top:{y - fs * .6:.0f}px;font-size:{fs}px;color:{col}">{e(low(W[i]["t"]))}</div>')
        js.append(f"tl.fromTo('#c{i}',{{opacity:0,y:18,filter:'blur(6px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.16,ease:'power2.out'}},{r3(t_in)});")
        if t_out is not None:
            js.append(f"tl.set('#c{i}',{{opacity:0}},{r3(t_out)});")   # смена слова без наложения двух слов
        if bw:   # предложение-«проблема» в ч/б, как в референсе
            js.append(f"tl.to('.pose video',{{filter:'grayscale(1) contrast(1.06)',duration:.15,ease:'power2.inOut'}},{r3(t_in)});")
    css = f""".pose video{{filter:grayscale(0) contrast(1)}}
.stk{{position:absolute;left:0;right:0;text-align:center;font-family:SF;font-weight:800;line-height:1;letter-spacing:-.03em;white-space:nowrap}}
.sw{{display:inline-block;opacity:0}}
.cw{{position:absolute;left:0;right:0;text-align:center;font-family:SF;font-weight:800;line-height:1.2;letter-spacing:-.02em;opacity:0;
text-shadow:0 4px 22px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.5)}}"""
    body_html = (f'<div id="pA" class="pose">{vid("bg", "head.mp4", 1)}</div>' + '\n'.join(x for x in body if 'stk' in x) +
                 f'<div id="pB" class="pose">{vid("cut", "head_cut.webm", 2)}</div>' + '\n'.join(x for x in body if 'stk' not in x))
    js_full = "function build(){\nfit('.stk', 1000);\n" + '\n'.join(js) + '\n}'
    page('Проба 3 — expert-face', '#e9e4dc', css, body_html, js_full, [(M['head'], 'head.mp4'), (M['cut'], 'head_cut.webm')])


# ---------------------------------------------------------------- 4. сплит
def split():
    ACC, RED, BG, CREAM, MUTE = '#E07A4B', '#E5484D', '#0E0A08', '#F3E9DC', '#8C7F6C'
    P = pose(1.08, 540, 1365)
    SEAM = 928
    body, js = [], []
    js.append(f"tl.set('.pose',{js_obj(P)},0);")
    # подписи верхней панели — из spec['split'] (сценарий ролика); по умолчанию пример «Появление Claude»
    T = {'a_word': 'claude', 'a_title': 'Claude', 'a_sub': 'Anthropic', 'a_date': 'лето 2022',
         'b_word': 'chatgpt', 'b_title': 'ChatGPT', 'b_sub': 'OpenAI', 'b_date': '30.11.2022',
         'turn_word': 'раньше', 'turn_label': 'раньше', 'focus_word': 'создатели',
         'cross_word': 'отказались', 'cross_label': 'не выпустили'}
    T.update(S.get('split', {}))
    iC, iR, iG, iX = find(T['a_word']), find(T['turn_word']), find(T['b_word']), find(T['cross_word'])
    tC = 0 if iC is not None else None
    # верх: тёмная панель, ось времени, две карточки, стрелка «раньше», зачёркивание на «отказались»
    top = [f'<div id="top"><div id="tg"></div><div id="tin">',
           '<div id="axis"></div>',
           f'<div id="cardA" class="card dark"><i></i><b>{e(T["a_title"])}</b><span>{e(T["a_sub"])}</span></div>',
           f'<div id="pinA" class="pin" style="left:299px"></div><div id="dotA" class="pdot" style="left:290px;background:{ACC}"></div>',
           f'<div id="labA" class="lab" style="left:300px;color:{ACC}">{e(T["a_date"])}</div>',
           f'<div id="cardB" class="card light"><i></i><b>{e(T["b_title"])}</b><span>{e(T["b_sub"])}</span></div>',
           f'<div id="pinB" class="pin" style="left:719px;background:#cfc8bd"></div><div id="dotB" class="pdot" style="left:710px;background:#e9e4dc"></div>',
           f'<div id="labB" class="lab" style="left:720px;color:#d6cfc4">{e(T["b_date"])}</div>',
           f'<svg id="arr" viewBox="0 0 1080 928" width="1080" height="928"><path id="arrp" d="M312 690 C 400 762, 620 762, 706 694" fill="none" stroke="{ACC}" stroke-width="6" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/>'
           f'<path id="arrh" d="M684 680 L708 692 L700 717" fill="none" stroke="{ACC}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>'
           f'<path id="strike" d="M150 318 L452 474" fill="none" stroke="{RED}" stroke-width="9" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/></svg>',
           f'<div id="labR" class="big" style="color:{ACC}">{e(T["turn_label"])}</div>',
           f'<div id="labX" class="lab" style="left:212px;top:532px;color:{RED};font-size:30px">{e(T["cross_label"])}</div>',
           '</div></div>']
    js.append("tl.fromTo('#axis',{scaleX:0},{scaleX:1,duration:.4,ease:'power2.inOut'},0);")
    js.append("tl.to('#tin',{y:-8,duration:%s,ease:'sine.inOut'},0);" % DUR)

    def pop(sel, t):
        js.append(f"tl.fromTo('{sel}',{{opacity:0,scale:.94,y:10}},{{opacity:1,scale:1,y:0,duration:.3,ease:'power2.out'}},{r3(t)});")
    if tC is not None:
        pop('#cardA', 0)
        js.append("tl.fromTo('#pinA',{scaleY:0},{scaleY:1,duration:.25,ease:'power2.out'},.2);")
        js.append("tl.fromTo(['#dotA','#labA'],{opacity:0},{opacity:1,duration:.2},.35);")
    if iR is not None:
        t = W[iR]['s']
        js.append(f"tl.to('#arrp',{{attr:{{'stroke-dashoffset':0}},duration:.45,ease:'power2.inOut'}},{r3(t)});")
        js.append(f"tl.to('#arrh',{{opacity:1,duration:.1}},{r3(t + .4)});")
        pop('#labR', t + .1)
    if iG is not None:
        t = W[iG]['s']
        pop('#cardB', max(0, t - .05))
        js.append(f"tl.fromTo('#pinB',{{scaleY:0}},{{scaleY:1,duration:.25,ease:'power2.out'}},{r3(t + .15)});")
        js.append(f"tl.fromTo(['#dotB','#labB'],{{opacity:0}},{{opacity:1,duration:.2}},{r3(t + .3)});")
    iS = find(T['focus_word'])
    if iS is not None:   # верх меняется и в середине хука: фокус на карточке Claude, ChatGPT уходит в тень
        t = W[iS]['s']
        js.append(f"tl.to('#cardA',{{scale:1.06,borderColor:'{ACC}',duration:.35,ease:'power2.inOut'}},{r3(t)});")
        js.append(f"tl.to(['#cardB','#pinB','#dotB','#labB'],{{opacity:.45,duration:.35,ease:'power2.inOut'}},{r3(t + .1)});")
    if iX is not None:
        t = W[iX]['s']
        js.append(f"tl.to('#cardA',{{filter:'grayscale(1)',opacity:.55,scale:1,duration:.3,ease:'power2.inOut'}},{r3(t)});")
        js.append(f"tl.to('#strike',{{attr:{{'stroke-dashoffset':0}},duration:.3,ease:'power2.inOut'}},{r3(t + .05)});")
        pop('#labX', t + .2)
    # подписи на шве: по 1–2 слова, строчными, без знаков препинания
    chunks = []
    for a, b in SENT:
        for j in range(a, b, 2):
            chunks.append(list(range(j, min(j + 2, b))))
    for c, ch in enumerate(chunks):
        t_in = max(0, W[ch[0]]['s'] - .03)
        body.append(f'<div id="k{c}" class="seam">{e(" ".join(clean(low(W[i]["t"])) for i in ch))}</div>')
        js.append(f"tl.fromTo('#k{c}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.12,ease:'power2.out'}},{r3(t_in)});")
        if c + 1 < len(chunks):
            js.append(f"tl.to('#k{c}',{{opacity:0,duration:.06,ease:'none'}},{r3(W[chunks[c + 1][0]]['s'] - .04)});")
    css = f"""#top{{position:absolute;left:0;top:0;width:1080px;height:{SEAM}px;background:{BG};overflow:hidden}}
#tg{{position:absolute;inset:0;background-image:radial-gradient(rgba(243,233,220,.07) 1.5px,transparent 1.6px);background-size:36px 36px}}
#tin{{position:absolute;inset:0;transform-origin:520px 560px;scale:1.12}}
#axis{{position:absolute;left:110px;top:609px;width:820px;height:3px;background:#5A4A3E;transform-origin:0 50%}}
.card{{position:absolute;top:300px;width:350px;height:190px;border-radius:24px;box-sizing:border-box;padding:30px 34px;opacity:0}}
.card i{{position:absolute;left:34px;top:30px;width:16px;height:16px;border-radius:50%}}
.card b{{position:absolute;left:34px;top:72px;font:700 64px/1 SF;letter-spacing:-.02em}}
.card span{{position:absolute;left:36px;top:146px;font:500 28px/1 Menlo,monospace}}
.dark{{left:125px;background:#1C1511;border:2px solid #3B2C22}}.dark i{{background:{ACC}}}.dark b{{color:{CREAM}}}.dark span{{color:{MUTE}}}
.light{{left:545px;background:#ECE8E2}}.light i{{background:#141414}}.light b{{color:#141414;font-size:58px}}.light span{{color:#6B665F}}
.pin{{position:absolute;top:490px;width:3px;height:120px;background:{ACC};transform-origin:50% 0}}
.pdot{{position:absolute;top:601px;width:20px;height:20px;border-radius:50%;opacity:0}}
.lab{{position:absolute;top:640px;font:500 30px/1 Menlo,monospace;translate:-50% 0;white-space:nowrap;opacity:0}}
.big{{position:absolute;left:509px;top:768px;translate:-50% 0;font:800 46px/1 SF;letter-spacing:-.01em;opacity:0}}
#arr{{position:absolute;left:0;top:0}}
.seam{{position:absolute;left:0;right:0;top:{SEAM - 52}px;text-align:center;font:800 88px/1.18 SF;letter-spacing:-.02em;color:#fff;opacity:0;
text-shadow:0 4px 18px rgba(0,0,0,.65),0 1px 3px rgba(0,0,0,.6)}}"""
    body_html = (f'<div class="pose">{vid("bg", "head.mp4", 1)}</div>' + '\n'.join(top) + '\n'.join(body))
    js_full = "function build(){\n" + '\n'.join(js) + '\n}'
    page('Проба 4 — сплит', BG, css, body_html, js_full, [(M['head'], 'head.mp4')])


{'collage': collage, 'mono': mono, 'face': face, 'split': split}[STYLE]()
