import os
#!/usr/bin/env python3
"""build_monophoto.py <spec.json> <out_dir> [--photos <dir>]: mono-typewriter + «живые фото» (HyperFrames).

Основа — проба 2 (mono): серый фон, текст печатается по ходу речи, красный курсор, силуэт → красная точка → лицо в ч/б.
Поверх — приём из «Истории ИИ»: фото-отпечатки на бумаге со скотчем прилетают из глубины, живут (медленный дрейф и
наезд внутри кадра), ярлыки печатаются по буквам, штамп с датой опускается без отскока, кисть рисует стрелки.
Фото лежат ЗА вырезкой двойника, поэтому голова частично перекрывает их нижние углы, это даёт глубину.
Нет файла фото → серая заглушка с подписью (только для проверки вёрстки, автору такое не отдаём).

Правила автора: без курсива, без пружин (только ease in-out и power2.out без перелёта), без звуков на склейках,
шрифты только с Mac через local(); текст ниже 250 px, справа 140 px свободно, низ ниже 1520 px не занят."""
import html, json, re, shutil, sys
from pathlib import Path

SPEC, OUT = sys.argv[1], Path(sys.argv[2])
PHOTOS = Path(sys.argv[sys.argv.index('--photos') + 1]) if '--photos' in sys.argv else None
S = json.load(open(SPEC)); DUR = S['dur']; M = S['media']; W = S['words']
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
RED, INK, BG = '#E3201B', '#000000', '#F2F2F2'
e = html.escape
clean = lambda t: re.sub(r'[.,:;!?«»]', '', t)
r3 = lambda x: round(x, 3)

# Титры: по сколько слов в строке 1 (мелко) и строке 2 (крупно, последнее слово жирное). Сумма = числу слов спеки.
CHUNKS = [(3, 2), (2, 2), (5, 3), (5, 2), (3, 2), (3, 2)]
assert sum(a + b for a, b in CHUNKS) == len(W), (sum(a + b for a, b in CHUNKS), len(W))
SQ_CHUNK = 1          # красная волна под ключевым словом этого титра («отказались»)


def pose(sc, X, Y):
    return {'scale': sc, 'x': round(X - sc * CX, 1), 'y': round(Y - sc * CY, 1)}


def js_obj(d):
    return '{' + ','.join(f'{k}:{json.dumps(v)}' for k, v in d.items()) + '}'


def wi(word, nth=0):
    hits = [i for i, w in enumerate(W) if clean(w['t']).lower() == word.lower()]
    return hits[nth]


ts = lambda word, nth=0: W[wi(word, nth)]['s']
te = lambda word, nth=0: W[wi(word, nth)]['e']

body_back, body_front, js, cur, hl = [], [], [], [], []

# ------------------------------------------------------------------ титры-машинка
chunks, k = [], 0
for n1, n2 in CHUNKS:
    chunks.append((list(range(k, k + n1)), list(range(k + n1, k + n1 + n2)))); k += n1 + n2
letters, n, floor = {}, 0, 0.0
key0 = chunks[0][1][-1]
DOT_T = r3(W[key0]['e'] + .02)
exits = {}
for ci, (l1, l2) in enumerate(chunks):
    letters[ci] = []
    for li, (fs, top, idx) in enumerate(((78, 352, l1), (120, 446, l2))):
        spans = []
        for i in idx:
            text = clean(W[i]['t']); s, en = max(W[i]['s'], floor), max(W[i]['e'], floor + .05); step = (en - s) / max(1, len(text))
            ws = []
            for q, ch in enumerate(text):
                lid = f'L{n}'; n += 1; t = r3(s + q * step)
                letters[ci].append((lid, t)); cur.append((t, lid, 1)); hl.append((t, lid))
                ws.append(f'<span id="{lid}" class="ch">{e(ch)}</span>')
            hl.append((r3(en + .04), ''))
            spans.append(('<b class="kw">' + ''.join(ws) + '</b>') if i == l2[-1] else ''.join(ws))
        body_front.append(f'<div class="ln t{ci}" id="T{ci}_{li}" style="top:{top}px;font-size:{fs}px"><span class="in">{"<span class=sp> </span>".join(spans)}</span></div>')
    t_end = max(t for _, t in letters[ci])
    if ci + 1 < len(chunks):
        nxt = W[chunks[ci + 1][0][0]]['s']
        t0 = r3(min(max(DOT_T + .05, nxt - .25), nxt - .22)) if ci == 0 else r3(max(t_end + .06, nxt - .22))
        exits[ci] = t0; floor = t0 + .16          # следующий титр не начнёт печататься, пока этот не ушёл
        js.append(f"tl.to('.t{ci}',{{opacity:0,duration:.16,ease:'power2.inOut'}},{t0});")
        if ci == SQ_CHUNK:
            js.append(f"tl.to('#squig',{{opacity:0,duration:.16,ease:'power2.inOut'}},{t0});")


def blink(t0, t1, lid):
    t = t0 + .4; vis = 0
    while t < t1 - .05:
        cur.append((r3(t), lid, vis)); vis ^= 1; t += .4
    cur.append((r3(t1 - .02), lid, 1))


for ci in range(len(chunks)):
    L = letters[ci]; t_end = max(t for _, t in L)
    if ci in exits:
        blink(t_end, exits[ci], L[-1][0]); cur.append((exits[ci], '', 0))
    else:
        blink(t_end, DUR, L[-1][0])
    for lid, t in L:
        js.append(f"tl.set('#{lid}',{{opacity:1}},{t});")
cur.sort(key=lambda x: x[0]); hl.sort(key=lambda x: x[0])

# ------------------------------------------------------------------ двойник: силуэт → точка → лицо
P0, P1 = pose(1.5, 540, 1250), pose(1.0, 540, 1190)
P1X, P1Y = 540, 1190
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

# ------------------------------------------------------------------ живые фото, ярлыки, штамп, кисть
media = [(M['cut'], 'head_cut.webm'), (M['cut'], 'head_cut2.webm')]
credits = []


def photo(pid, file, cx, cy, w, h, rz, t_in, pos='50% 30%', note=''):
    """Отпечаток на бумаге: поле 18 px, скотч, тень; влетает из глубины за .8 с, потом дрейфует и медленно наезжает."""
    src = PHOTOS / file if PHOTOS and file else None
    if src and src.exists():
        media.append((str(src), file)); inner = f'<div class="win"><div class="img" id="{pid}i" style="background-image:url(media/{file});background-position:{pos}"></div></div>'
    else:
        inner = f'<div class="win"><div class="img ph0" id="{pid}i"><span>{e(note or "фото")}</span></div></div>'
    body_back.append(f'<div class="print" id="{pid}" style="left:{cx - w / 2}px;top:{cy - h / 2}px;width:{w}px;height:{h}px">{inner}<div class="tape"></div></div>')
    js.append(f"tl.fromTo('#{pid}',{{opacity:0,z:-700,rotationY:{-24 if cx < 540 else 24},rotationX:12,rotation:{rz * 3},transformPerspective:1800}},"
              f"{{opacity:1,z:0,rotationY:0,rotationX:0,rotation:{rz},duration:.6,ease:'power2.inOut'}},{r3(t_in)});")
    js.append(f"tl.fromTo('#{pid}i',{{scale:1}},{{scale:1.08,duration:{r3(DUR - t_in)},ease:'none'}},{r3(t_in)});")
    sway(pid, t_in + .6)


def sway(pid, t0, per=1.9):
    reps = int((DUR - t0) / per) - 1
    if reps >= 0:
        js.append(f"tl.to('#{pid}',{{rotationY:{-2.5 if ord(pid[-1]) % 2 else 2.5},rotationX:1.5,duration:{per},ease:'sine.inOut',yoyo:true,repeat:{reps}}},{r3(t0)});")


def card(cid, cx, cy, w, h, rz, t_in, svg=''):
    """Пустая бумажная карточка; svg — рисунок кистью внутри неё (координаты карточки)."""
    body_back.append(f'<div class="print paper" id="{cid}" style="left:{cx - w / 2}px;top:{cy - h / 2}px;width:{w}px;height:{h}px">'
                     f'<svg class="cink" viewBox="0 0 {w} {h}">{svg}</svg><div class="tape"></div></div>')
    js.append(f"tl.fromTo('#{cid}',{{opacity:0,z:-700,rotationY:{-24 if cx < 540 else 24},rotationX:12,rotation:{rz * 3},transformPerspective:1800}},"
              f"{{opacity:1,z:0,rotationY:0,rotationX:0,rotation:{rz},duration:.6,ease:'power2.inOut'}},{r3(t_in)});")
    sway(cid, t_in + .6)


TAGN = [0]


def tag(text, cx, cy, rz, t0, dur, fs=40):
    """Ярлык на бумажной полоске, буквы печатаются по одной за dur секунд."""
    tid = f'tg{TAGN[0]}'; TAGN[0] += 1
    chars = ''.join(f'<span class="ch" id="{tid}c{q}">{e(c)}</span>' for q, c in enumerate(text))
    body_front.append(f'<div class="tag" id="{tid}" style="left:{cx}px;top:{cy}px;font-size:{fs}px;rotate:{rz}deg">{chars}</div>')
    js.append(f"tl.fromTo('#{tid}',{{opacity:0,y:8}},{{opacity:1,y:0,duration:.18,ease:'power2.out'}},{r3(t0 - .12)});")
    for q in range(len(text)):
        js.append(f"tl.set('#{tid}c{q}',{{opacity:1}},{r3(t0 + dur * q / max(1, len(text)))});")
    return tid


def stamp(sid, text, cx, cy, rz, t0, t1, fs=104):
    body_front.append(f'<div class="stamp" id="{sid}" style="left:{cx}px;top:{cy}px;font-size:{fs}px;rotate:{rz}deg"><div>{e(text)}</div></div>')
    js.append(f"tl.fromTo('#{sid}',{{opacity:0,scale:1.04}},{{opacity:.92,scale:1,duration:.55,ease:'power2.out'}},{r3(t0)});")
    js.append(f"tl.to('#{sid}',{{opacity:0,duration:.3,ease:'power2.inOut'}},{r3(t1)});")


BR = []


def brush(bid, d, color, width, t0, dur, into=None):
    """Мазок кистью: толщина меняется по длине, кончик ведёт линию, скорость медленно-быстро-медленно.
    into — список, куда положить разметку (svg внутри карточки); иначе общий слой кисти поверх всего."""
    (BR if into is None else into).append(f'<path id="{bid}" d="{d}" stroke="{color}" stroke-width="{width}" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1" opacity="0"/>'
              f'<circle id="{bid}t" r="{width * .7:.1f}" fill="{color}" opacity="0"/>')
    js.append(f"drawPart('#{bid}','#{bid}t','{color}',{width},{r3(t0)},{r3(dur)});")


# --- Двойник уходит в круглый значок внизу слева (тот же круг, что раскрыл лицо), сцену занимают фото.
#     Круг в координатах рендера: центр чуть ниже глаз, чтобы попали и глаза, и рот.
BX, BY, BR_ = 245, 1335, 175                       # значок на экране: центр и радиус
CCX, CCY, CR = CX, CY + 110, 270                    # тот же круг на кадре рендера
def to_badge(t):
    sc = BR_ / CR
    js.append(f"tl.to('#person',{{...{js_obj({'scale': round(sc, 4), 'x': round(BX - sc * CCX, 1), 'y': round(BY - sc * CCY, 1)})},duration:.8,ease:'power2.inOut'}},{r3(t)});")
    js.append(f"tl.to('#face',{{clipPath:'circle({CR}px at {CCX}px {CCY}px)',duration:.8,ease:'power2.inOut'}},{r3(t)});")
    js.append(f"tl.to('#vign',{{opacity:0,duration:.6,ease:'power2.inOut'}},{r3(t)});")
    js.append(f"tl.fromTo('#ring',{{opacity:0,scale:.92}},{{opacity:1,scale:1,duration:.35,ease:'power2.out'}},{r3(t + .65)});")
body_front.append(f'<div id="ring" style="left:{BX - BR_ - 5}px;top:{BY - BR_ - 5}px;width:{2 * BR_ + 10}px;height:{2 * BR_ + 10}px"></div>')

# --- «Это брат и сестра Дарио и Даниэла Амодеи»: большой отпечаток Дарио, рядом карточка Даниэлы (свободного фото нет)
t_dar, t_dan = ts('дарио'), ts('даниэла')
to_badge(t_dar - .55)
photo('pd', 'dario.jpg', 360, 890, 520, 560, -3, t_dar - .55, pos='50% 22%', note='фото Дарио')
dsvg = []
brush('dn1', 'M175 80 a70 70 0 1 1 -0.1 0', '#5A5A5A', 7, t_dan + .25, .45, into=dsvg)          # силуэт без лица: голова
brush('dn2', 'M60 340 C70 240, 280 240, 290 340', '#5A5A5A', 7, t_dan + .62, .4, into=dsvg)       # плечи
card('cd', 755, 900, 350, 430, 4, t_dan - .55, svg=''.join(dsvg))
tag('Дарио', 500, 1150, -3, t_dar, te('дарио') - t_dar)
tag('Даниэла', 790, 1110, 2, t_dan, te('даниэла') - t_dan)

# --- «В 2021 году они ушли из OpenAI … основали Anthropic»: пара съезжается влево, штамп 2021, ярлык OpenAI,
#     кисть рисует стрелку, пара переезжает вправо к ярлыку Anthropic
t_pair = r3(exits[2] - .05)
js.append(f"tl.to(['#tg0','#tg1'],{{opacity:0,duration:.25,ease:'power2.inOut'}},{t_pair});")
js.append(f"tl.to('#pd',{{x:-105,y:-90,scale:.7,rotation:-6,duration:.7,ease:'power2.inOut'}},{t_pair});")
js.append(f"tl.to('#cd',{{x:-345,y:-70,scale:.7,rotation:5,duration:.7,ease:'power2.inOut'}},{t_pair});")
stamp('st21', '2021', 790, 820, 6, ts('2021') - .05, ts('основали') - .25)
tag('OpenAI', 290, 1040, -2, ts('openai'), te('openai') - ts('openai'))
brush('arr', 'M550 760 C610 690, 690 690, 740 748', RED, 9, ts('основали'), .5)
brush('arrh', 'M706 752 L742 750 L732 714', RED, 9, ts('основали') + .5, .22)
t_mv = ts('основали') + .2
DX = 400
js.append(f"tl.to('#pd',{{x:{-105 + DX},duration:.9,ease:'power2.inOut'}},{r3(t_mv)});")
js.append(f"tl.to('#cd',{{x:{-345 + DX},duration:.9,ease:'power2.inOut'}},{r3(t_mv)});")
js.append(f"tl.to(['#arr','#arrh'],{{opacity:0,duration:.4,ease:'power2.inOut'}},{r3(t_mv + .6)});")
js.append(f"tl.to('#tg2',{{opacity:.45,duration:.4,ease:'power2.inOut'}},{r3(t_mv + .6)});")
tag('Anthropic', 735, 1040, 2, ts('anthropic') + .05, te('anthropic') - ts('anthropic'))
# «безопаснее»: красный овал кистью вокруг ярлыка Anthropic
brush('safe', 'M596 1048 C588 988, 876 984, 874 1038 C872 1094, 604 1096, 602 1052', RED, 7, ts('безопаснее'), .55)

credit_line = ''
if PHOTOS and (PHOTOS / 'credits.json').exists():
    cr = json.load(open(PHOTOS / 'credits.json'))
    credit_line = ' · '.join(f"Фото: {c['author']} · {c['license']} · Wikimedia Commons" for c in cr if c['file'] in {m[1] for m in media})
if credit_line:
    body_front.append(f'<div id="credit">{e(credit_line)}</div>')
    js.append(f"tl.fromTo('#credit',{{opacity:0}},{{opacity:1,duration:.3}},{r3(t_dar - .2)});")
    js.append(f"tl.to('#credit',{{opacity:0,duration:.3}},{r3(DUR - .3)});")

# ------------------------------------------------------------------ страница
sq = f"""{{ const kw = document.querySelector('.t{SQ_CHUNK} b'), b = box(kw), y = b.y + b.h * .98, w = b.w * .9;
  let d = `M0 6`; for (let x = 0; x <= w; x += 14) d += ` Q${{x + 7}} ${{(x / 14) % 2 ? 12 : 0}} ${{x + 14}} 6`;
  document.getElementById('sq').setAttribute('d', d); gsap.set('#squig', {{x:b.x, y:y, width:w, height:14}});
  tl.to('#sq', {{attr:{{'stroke-dashoffset':0}}, duration:.3, ease:'power2.inOut'}}, {r3(W[chunks[SQ_CHUNK][1][-1]]['e'] + .08)}); }}"""
FONTS = """@font-face{font-family:'AV';font-weight:400;src:local('AvenirNext-Regular'),local('Avenir Next Regular');}
@font-face{font-family:'AV';font-weight:500;src:local('AvenirNext-Medium'),local('Avenir Next Medium');}
@font-face{font-family:'AV';font-weight:700;src:local('AvenirNext-Bold'),local('Avenir Next Bold');}
html,body{margin:0}#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:AV}
.full{position:absolute;left:0;top:0;width:1080px;height:1920px}.pose{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0}
"""
css = f"""#sil{{filter:brightness(0)}}#face{{filter:grayscale(1) contrast(1.08) brightness(1.03);opacity:0}}
#vign{{position:absolute;inset:0;background:linear-gradient(to bottom,rgba(154,154,154,.55),rgba(154,154,154,0) 20%,rgba(154,154,154,0) 74%,rgba(154,154,154,.7))}}
#grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(120,120,120,.22) 1px,transparent 1px),linear-gradient(90deg,rgba(120,120,120,.22) 1px,transparent 1px);background-size:108px 108px}}
.ln{{position:absolute;left:0;right:0;text-align:center;white-space:pre;line-height:1;font-weight:400;letter-spacing:-.01em;color:{INK}}}
.ln b{{font-weight:700}}.ln .in{{display:inline-block}}.ch{{opacity:0}}
#ring{{position:absolute;border-radius:50%;border:5px solid {RED};box-sizing:border-box;opacity:0}}
#hl{{position:absolute;left:0;top:0;width:10px;height:10px;transform-origin:0 0;background:rgba(227,32,27,.3);opacity:0}}
#cur{{position:absolute;left:0;top:0;width:6px;height:10px;transform-origin:0 0;background:{RED};opacity:0}}
#guides .gl{{position:absolute;left:0;top:0;height:2px;background:#8A8A8A;transform-origin:0 50%}}
#guides .gv{{position:absolute;left:0;top:0;width:2px;background:#8A8A8A;transform-origin:50% 0}}
#guides .glab{{position:absolute;left:0;top:0;font:500 26px/1 Menlo,monospace;color:#A0A0A0}}
#dot{{position:absolute;left:0;top:0;width:30px;height:30px;margin:-15px 0 0 -15px;border-radius:50%;background:{RED};opacity:0}}
#squig{{position:absolute;left:0;top:0;overflow:visible}}
.print{{position:absolute;box-sizing:border-box;background:#FFFFFF;padding:18px 18px 22px;box-shadow:0 3px 0 #D9D9D9,0 26px 44px rgba(0,0,0,.24);opacity:0;transform-style:preserve-3d}}
.print .img{{width:100%;height:100%;background-size:cover;filter:grayscale(1) contrast(1.12) brightness(1.02);transform-origin:50% 35%}}
.print .ph0{{background:#C9C9C9;display:flex;align-items:center;justify-content:center;font:500 30px/1.2 AV;color:#6E6E6E}}
.win{{width:100%;height:100%;overflow:hidden}}.cink{{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible}}.cink path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
.paper{{background:#FAFAF7}}
.tape{{position:absolute;left:50%;top:-18px;width:128px;height:38px;margin-left:-64px;background:rgba(222,220,212,.86);rotate:-3deg;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.tag{{position:absolute;translate:-50% -50%;white-space:nowrap;background:#FFFFFF;color:{INK};font-weight:700;line-height:1;padding:12px 20px 14px;
 box-shadow:0 2px 0 #D9D9D9,0 12px 22px rgba(0,0,0,.18);opacity:0}}
.stamp{{position:absolute;translate:-50% -50%;color:{RED};border:7px solid {RED};padding:10px;opacity:0;mix-blend-mode:multiply}}
.stamp div{{border:3px solid {RED};padding:6px 34px 10px;font-weight:700;line-height:1;letter-spacing:.01em}}
#ink{{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:visible}}#ink path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
#credit{{position:absolute;left:420px;right:150px;top:1440px;font:500 20px/1.3 AV;color:#7A7A7A;opacity:0}}"""
body_html = ('<div id="grid"></div><div id="back">' + '\n'.join(body_back) + '</div>'
             f'<div id="person" class="pose"><video id="sil" class="full" src="media/head_cut.webm" data-start="0" data-duration="{DUR}" data-media-start="0" data-track-index="1" muted playsinline></video>'
             f'<video id="face" class="full" src="media/head_cut2.webm" data-start="0" data-duration="{DUR}" data-media-start="0" data-track-index="2" muted playsinline></video></div>'
             '<div id="vign"></div>'
             '<div id="guides"><div class="gl" id="g1"></div><div class="gl" id="g2"></div><div class="gv" id="g3"></div><div class="gv" id="g4"></div><div class="glab" id="g5"></div></div>'
             f'<svg id="ink" viewBox="0 0 1080 1920">{"".join(BR)}</svg>'
             '<div id="hl"></div>' + '\n'.join(body_front) +
             f'<div id="cur"></div><div id="dot"></div><svg id="squig" width="10" height="10"><path id="sq" fill="none" stroke="{RED}" stroke-width="6" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/></svg>')
js_full = f"""const CUR = {json.dumps(cur)}, HL = {json.dumps(hl)};
function box(el){{ const r = el.getBoundingClientRect(), o = document.getElementById('root').getBoundingClientRect(), k = o.width / 1080;
  return {{x:(r.left - o.left) / k, y:(r.top - o.top) / k, w:r.width / k, h:r.height / k}}; }}
function fit(sel, maxw){{ document.querySelectorAll(sel).forEach(el => {{ const w = box(el).w;
  if (w > maxw) el.style.fontSize = (parseFloat(getComputedStyle(el).fontSize) * maxw / w).toFixed(1) + 'px'; }}); }}
function fs(el){{ return parseFloat(getComputedStyle(el.closest('.ln')).fontSize); }}
function drawPart(sel, tipSel, color, w, at, dur){{
  const p = document.querySelector(sel), tip = document.querySelector(tipSel), L = p.getTotalLength(), o = {{k:0}};
  tl.to(o, {{k:1, duration:dur, ease:'power2.inOut', onUpdate(){{
      const k = o.k; p.setAttribute('stroke-dashoffset', 1.1 - 1.1 * k); p.setAttribute('opacity', k > 0.002 ? 1 : 0);
      p.setAttribute('stroke-width', (w * (k < .5 ? .45 + 1.1 * k : 1 - .8 * (k - .5))).toFixed(2));
      const q = p.getPointAtLength(L * k); tip.setAttribute('cx', q.x); tip.setAttribute('cy', q.y);
      tip.setAttribute('opacity', k > 0 && k < 1 ? .9 : 0); }} }}, at);
}}
function build(){{
document.querySelectorAll('.ln').forEach(l => {{ const w = box(l.querySelector('.in')).w; if (w > 940) l.style.fontSize = (parseFloat(getComputedStyle(l).fontSize) * 940 / w).toFixed(1) + 'px'; }});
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
doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=1080, height=1920">
<title>Проба mono + живые фото</title><script src="vendor/gsap.min.js"></script><style>{FONTS}html,body,#root{{background:{BG}}}{css}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{DUR}">
{body_html}
<audio id="voice" class="clip" src="media/voice.wav" data-start="0" data-duration="{DUR}" data-volume="1"></audio>
</div><script>
window.__timelines = window.__timelines || {{}};
let tl;
{js_full}
document.fonts.ready.then(() => {{ tl = gsap.timeline({{paused:true}}); build(); tl.set({{}}, {{}}, {DUR}); window.__timelines["main"] = tl; }});
</script></body></html>"""
(OUT / 'media').mkdir(parents=True, exist_ok=True); (OUT / 'vendor').mkdir(exist_ok=True)
shutil.copy(GSAP, OUT / 'vendor' / 'gsap.min.js')
for src, dst in media:
    if not (OUT / 'media' / dst).exists() or (OUT / 'media' / dst).stat().st_size != Path(src).stat().st_size:
        shutil.copy(src, OUT / 'media' / dst)
shutil.copy(M['voice'], OUT / 'media' / 'voice.wav')
(OUT / 'index.html').write_text(doc)
print('ok', OUT / 'index.html', '| фото:', [m[1] for m in media[2:]] or 'заглушки')
