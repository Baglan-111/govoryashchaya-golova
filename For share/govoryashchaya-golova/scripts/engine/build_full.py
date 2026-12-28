import os
#!/usr/bin/env python3
"""build_full.py <spec.json> <out_dir> [--photos <dir>]: полный рилс «Появление Claude», 46,5 с.
Стиль mono-typewriter + живые карточки + плавное движение по референсу DghOntTgerG (см. styles/mono-typewriter, раздел 9).
Правки из critique.md: хук печатается быстрее голоса, двойник всё время в полный размер, титры не заходят в правые 140 px,
логотип на футболке уходит в мягкий низ кадра, на месте фото без разрешения — бумажная карточка с именем. Основа — build_monomotion.py.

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
CHUNKS = [(3, 2), (2, 2), (5, 3), (5, 2), (3, 2), (3, 2), (1, 2), (3, 2), (2, 2), (4, 2), (3, 3), (3, 1), (2, 2), (3, 2),
          (5, 2), (4, 3), (4, 2), (3, 2), (1, 2), (3, 2), (3, 2)]
FAST = {0: .05, 1: None}   # хук печатается быстрее голоса (0,035 с на букву): целиком к 1 с, ставка к 3,3 с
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
fast_t = [0.0]
key0 = chunks[0][1][-1]
DOT_T = r3(W[key0]['e'] + .02)
exits = {}
for ci, (l1, l2) in enumerate(chunks):
    letters[ci] = []
    for li, (fs, top, idx) in enumerate(((78, 352, l1), (120, 446, l2))):
        spans = []
        for i in idx:
            text = clean(W[i]['t'])
            if ci in FAST:
                s = max(floor, FAST[ci] or 0, fast_t[0]); step = .035; en = s + step * len(text); fast_t[0] = en + .06
            else:
                s, en = max(W[i]['s'], floor), max(W[i]['e'], floor + .05); step = (en - s) / max(1, len(text))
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


# --- Движение по референсу @nikhilmotion.vlc (DghOntTgerG), переведённое в mono:
#     двойник всё время в кадре; карточки выходят из-за его головы и уходят за неё; каждое новое появление
#     отмечает тонкое кольцо-волна; «OpenAI» облетает голову по кругу и прячется за неё; всё на сцене
#     медленно дышит. Входы замедляются к концу (power3.out без перелёта), уходы через размытие.
import math
HX, HY = 540, 1000                                   # откуда выходят карточки: за головой двойника


def wob(cx, cy, rx, ry, a0=-100, sweep=375, seed=1, n=56):
    """Неровный «рисованный» овал: радиус чуть гуляет, конец заходит за начало (как ручкой от руки)."""
    pts = []
    for k in range(n + 1):
        a = math.radians(a0 + sweep * k / n)
        m = 1 + .035 * math.sin(3 * a + seed) + .02 * math.sin(5 * a + 2 * seed)
        pts.append((cx + rx * m * math.cos(a), cy + ry * m * math.sin(a)))
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)


RIP = [0]


def ripple(cx, cy, r, t, color=INK, seed=1):
    """Кольцо-волна: рисуется за .25 с, расходится от .6 до 1.22 радиуса и гаснет, линия истончается. .85 с."""
    rid = f'rp{RIP[0]}'; RIP[0] += 1; S2 = r * 1.3
    body_back.append(f'<svg class="rip" id="{rid}" style="left:{cx - S2}px;top:{cy - S2}px;width:{2 * S2}px;height:{2 * S2}px" viewBox="{cx - S2} {cy - S2} {2 * S2} {2 * S2}">'
                     f'<path id="{rid}p" d="{wob(cx, cy, r, r, seed=seed)}" stroke="{color}" stroke-width="5" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/></svg>')
    js.append(f"tl.fromTo('#{rid}',{{scale:.6,opacity:0}},{{scale:1.22,duration:.85,ease:'power2.out'}},{r3(t)});")
    js.append(f"tl.to('#{rid}',{{opacity:.85,duration:.12,ease:'power1.out'}},{r3(t)});")
    js.append(f"tl.to('#{rid}',{{opacity:0,duration:.55,ease:'power1.in'}},{r3(t + .3)});")
    js.append(f"tl.fromTo('#{rid}p',{{attr:{{'stroke-dashoffset':1.1,'stroke-width':6}}}},{{attr:{{'stroke-dashoffset':0,'stroke-width':1.6}},duration:.85,ease:'power2.out'}},{r3(t)});")


def float_(eid, t0, amp=6, rot=1.0, per=2.4):
    """Медленное дыхание внутреннего слоя: вверх-вниз и лёгкий наклон, чтобы ничего на сцене не стояло мёртво."""
    reps = int((DUR - t0) / per) - 1
    if reps >= 0:
        js.append(f"tl.fromTo('#{eid}',{{y:0,rotation:0}},{{y:{-amp},rotation:{rot if ord(eid[1]) % 2 else -rot},duration:{per},ease:'sine.inOut',yoyo:true,repeat:{reps}}},{r3(t0)});")


BASE = {}


def slot(sid, cx, cy, w, h, rz, inner, cls='print'):
    """Внешний слой двигает карточку по сцене, внутренний (.print) только дышит, твины друг другу не мешают."""
    BASE[sid] = (cx, cy)
    body_back.append(f'<div class="slot" id="{sid}" style="left:{cx - w / 2}px;top:{cy - h / 2}px;width:{w}px;height:{h}px;rotate:{rz}deg">'
                     f'<div class="{cls}" id="{sid}p">{inner}<div class="tape"></div></div></div>')


def emerge_to(sid, cx, cy, sc, t, rz0=0, first=False):
    """Выход из-за головы в точку (cx, cy) с масштабом sc; first=False — повторный выход, без мгновенной отрисовки."""
    bx, by = BASE[sid]; ir = '' if first else ',immediateRender:false'
    js.append(f"tl.fromTo('#{sid}',{{x:{HX - bx},y:{HY - by},scale:.35,rotation:{rz0},filter:'blur(6px)'}},"
              f"{{x:{cx - bx},y:{cy - by},scale:{sc},rotation:0,filter:'blur(0px)',duration:.9,ease:'power3.out'{ir}}},{r3(t)});")
    js.append(f"tl.fromTo('#{sid}p',{{opacity:0}},{{opacity:1,duration:.3,ease:'power1.out'{ir}}},{r3(t)});")


def exit_behind(sid, t, dur=.8):
    """Уход за голову: карточка уменьшается, размывается и прячется за двойником."""
    bx, by = BASE[sid]
    js.append(f"tl.to('#{sid}',{{x:{HX - bx},y:{HY - by},scale:.35,rotation:0,filter:'blur(6px)',duration:{dur},ease:'power2.in'}},{r3(t)});")
    js.append(f"tl.to('#{sid}p',{{opacity:0,duration:.3,ease:'power1.in'}},{r3(t + dur - .3)});")


def glide_to(sid, cx, cy, sc, rz, t, dur=.85):
    bx, by = BASE[sid]
    glide(sid, cx - bx, cy - by, sc, rz, t, dur)


def emerge(sid, cx, cy, t, rz0=0):
    """Карточка выходит из-за головы: из точки за двойником, маленькая и размытая, к своему месту за .9 с."""
    js.append(f"tl.fromTo('#{sid}',{{x:{HX - cx},y:{HY - cy},scale:.35,rotation:{rz0},filter:'blur(6px)'}},"
              f"{{x:0,y:0,scale:1,rotation:0,filter:'blur(0px)',duration:.9,ease:'power3.out'}},{r3(t)});")
    js.append(f"tl.fromTo('#{sid}p',{{opacity:0}},{{opacity:1,duration:.3,ease:'power1.out'}},{r3(t)});")


def glide(sid, x, y, sc, rz, t, dur=.85):
    """Переезд по сцене: плавно, с лёгким размытием в середине пути, как в движении камеры."""
    js.append(f"tl.to('#{sid}',{{x:{x},y:{y},scale:{sc},rotation:{rz},duration:{dur},ease:'power2.inOut'}},{r3(t)});")
    js.append(f"tl.to('#{sid}',{{filter:'blur(2.5px)',duration:{r3(dur / 2)},ease:'power1.in',yoyo:true,repeat:1}},{r3(t)});")


def photo_inner(pid, file, pos='50% 30%', note=''):
    src = PHOTOS / file if PHOTOS and file else None
    if src and src.exists():
        media.append((str(src), file))
        return f'<div class="win"><div class="img" id="{pid}i" style="background-image:url(media/{file});background-position:{pos}"></div></div>'
    return f'<div class="win"><div class="img ph0" id="{pid}i"><span>{e(note or "фото")}</span></div></div>'


# камера медленно наезжает на двойника всю вторую часть пробы
js.append(f"tl.to('#person',{{...{js_obj(pose(1.04, 540, 1180))},duration:{r3(DUR - 4.3)},ease:'none'}},4.3);")

# ================================================================== сцены полного рилса (46,5 с)
# Места на сцене: два над головой (слева/справа), центр над головой, колонка слева от лица (там лицо не закрыто).
CW, CH = 340, 300
L_, R_ = (300, 745), (760, 745)
TOP = (540, 730)
COL1, COL2 = (178, 985), (178, 1200)
SC2 = .62
HAS_PHOTO = bool(PHOTOS and (PHOTOS / 'dario.jpg').exists())


def nm(first, last='', fs=64):
    return f'<div class="nm"><b style="font-size:{fs}px">{e(first)}</b>' + (f'<span>{e(last)}</span>' if last else '') + '</div>'


def has(file):
    return bool(PHOTOS and (PHOTOS / file).exists())


def photo_card(pid, file, t_from, name, pos='50% 30%', kb=1.08, t_to=None):
    """Отпечаток с полем: фото (ч/б, медленный наезд), под ним имя и автор с лицензией из credits.json."""
    if file not in [m[1] for m in media]:
        media.append((str(PHOTOS / file), file))
    cr = json.load(open(PHOTOS / 'credits.json')) if (PHOTOS / 'credits.json').exists() else []
    c = next((c for c in cr if c['file'] == file), None)
    line = f"Фото: {c['author']}, {c['license']}" if c else ''
    js.append(f"tl.fromTo('#{pid}i',{{scale:1}},{{scale:{kb},duration:{r3((t_to or DUR) - t_from)},ease:'none'}},{r3(t_from)});")
    return (f'<div class="win" style="height:calc(100% - 52px)"><div class="img" id="{pid}i" style="background-image:url(media/{file});background-position:{pos}"></div></div>'
            f'<div class="pcap"><b>{e(name)}</b><span>{e(line)}</span></div>')


def dario_inner(pid, t_from, file='dario.jpg', pos='42% 22%'):
    """Фото Дарио, если оно скачано с Commons; иначе бумажная карточка с именем (серой заглушки в ролике нет)."""
    return photo_card(pid, file, t_from, 'Дарио Амодеи', pos=pos) if has(file) else nm('Дарио', 'Амодеи')


DCLS = 'print' if has('dario.jpg') else 'print paper'
DCLS2 = 'print' if has('dario2.jpg') else 'print paper'

# --- 4,3–7,4 с. «Это брат и сестра Дарио и Даниэла Амодеи»: две карточки выходят из-за головы
t_dar, t_dan = ts('дарио'), ts('даниэла')
slot('cd', *L_, CW, CH, -4, dario_inner('pd', t_dar - .5), cls=DCLS)
slot('cn', *R_, CW, CH, 4, nm('Даниэла', 'Амодеи'), cls='print paper')
emerge_to('cd', *L_, 1, t_dar - .5, rz0=-14, first=True)
ripple(*L_, 220, t_dar - .3, seed=1)
emerge_to('cn', *R_, 1, t_dan - .5, rz0=14, first=True)
ripple(*R_, 220, t_dan - .3, seed=4)
float_('cdp', t_dar + .4, amp=6, rot=1.0, per=2.3)
float_('cnp', t_dan + .4, amp=5, rot=1.0, per=2.6)

# --- 7,5–14,7 с. «В 2021 году они ушли из OpenAI с коллегами и основали Anthropic, чтобы делать ИИ безопаснее»
t_pair = r3(exits[2] - .05)
glide_to('cd', *COL1, SC2, 0, t_pair)
glide_to('cn', *COL2, SC2, -2, t_pair + .08)
stamp('st21', '2021', 545, 700, -4, ts('2021') - .05, ts('ушли') + .2, fs=100)
ORB = dict(cx=540, cy=902, R=200, tilt=44, t0=r3(ts('ушли') + .2), t1=r3(ts('основали') - .15), a0=-125, a1=150)
body_back.append('<div class="orb" id="oB">' + ''.join(f'<span class="oc">{e(c)}</span>' for c in 'OpenAI') + '</div>')
body_front.append('<div class="orb" id="oF">' + ''.join(f'<span class="oc">{e(c)}</span>' for c in 'OpenAI') + '</div>')
if has('openai_office.jpg'):
    OC = (540, 712)
    t_oc = r3(ts('ушли') + .25)
    slot('co', *OC, 380, 256, 2, photo_card('po', 'openai_office.jpg', t_oc, 'Офис OpenAI', pos='50% 55%', kb=1.06, t_to=te('коллегами') + .7), cls='print')
    emerge_to('co', *OC, 1, t_oc, rz0=9, first=True)
    ripple(*OC, 250, r3(t_oc + .2), seed=11)
    float_('cop', t_oc + .9, amp=4, rot=.6, per=2.4)
    exit_behind('co', r3(te('коллегами') - .05), dur=.7)
brush('arr', 'M196 868 C188 806, 236 770, 304 762', RED, 8, ts('основали'), .5)
brush('arrh', 'M278 744 L308 761 L284 785', RED, 8, ts('основали') + .5, .2)
js.append(f"tl.to(['#arr','#arrh','#arrt','#arrht'],{{opacity:0,duration:.4,ease:'power2.inOut'}},{r3(ts('интеллект') - .3)});")
AN = (540, 745)
an_chars = ''.join(f'<span class="ch" id="anc{q}">{e(c)}</span>' for q, c in enumerate('Anthropic'))
slot('an', *AN, 470, 160, -2, f'<div class="plt">{an_chars}</div>', cls='print paper')
t_an = ts('anthropic')
emerge_to('an', *AN, 1, t_an - .45, rz0=-8, first=True)
ripple(*AN, 270, t_an - .25, seed=7)
for q in range(9):
    js.append(f"tl.set('#anc{q}',{{opacity:1}},{r3(t_an + (te('anthropic') - t_an) * q / 9)});")
float_('anp', t_an + .5, amp=4, rot=.6, per=2.5)
brush('safe', wob(AN[0], AN[1], 285, 118, a0=200, sweep=372, seed=3, n=40), RED, 7, ts('безопаснее'), .6)
t_clr = r3(te('безопаснее') + .1)
exit_behind('cd', t_clr); exit_behind('cn', t_clr + .08); exit_behind('an', t_clr + .16)
js.append(f"tl.to(['#safe','#safet'],{{opacity:0,duration:.35,ease:'power2.inOut'}},{t_clr});")

# --- 15,1–20,5 с. «Летом 2022 года первая версия Claude уже работала. ChatGPT ещё не вышел»
stamp('st22', 'ЛЕТО 2022', 545, 700, -3, ts('2022') - .05, ts('первая') + .15, fs=88)
t_c1 = ts('claude', 1)
slot('cc', *L_, CW, 210, -3, nm('Claude', fs=72), cls='print paper')
emerge_to('cc', *L_, 1, t_c1 - .45, rz0=-12, first=True)
ripple(*L_, 200, t_c1 - .25, seed=2)
float_('ccp', t_c1 + .5, amp=5, rot=.8, per=2.4)
body_back.append(f'<div class="ghost" id="cg0" style="left:{R_[0] - CW / 2}px;top:{R_[1] - 105}px;width:{CW}px;height:210px;rotate:3deg">{nm("ChatGPT")}</div>')
js.append(f"tl.fromTo('#cg0',{{opacity:0,scale:.94}},{{opacity:1,scale:1,duration:.6,ease:'power2.out'}},{r3(ts('chatgpt', 1) - .2)});")
js.append(f"tl.to('#cg0',{{opacity:0,duration:.4,ease:'power2.inOut'}},{r3(ts('но') - .2)});")
glide_to('cc', *COL1, SC2, 0, r3(ts('но') - .15))

# --- 20,6–26,1 с. «Но в Anthropic боялись запустить гонку. Тогда им не хватило бы времени…»
tz = ts('запустить')
brush('ra1', 'M230 690 C430 676, 630 704, 826 688', INK, 9, tz, .55)
brush('ra1h', 'M796 668 L830 688 L798 710', INK, 9, tz + .55, .18)
brush('ra2', 'M230 786 C430 800, 630 772, 826 784', INK, 9, tz + .12, .55)
brush('ra2h', 'M796 764 L830 784 L798 806', INK, 9, tz + .67, .18)
brush('rax', 'M250 836 C450 760, 650 720, 830 640', RED, 11, ts('гонку') + .3, .45)
js.append(f"tl.to({json.dumps([f'#{b}{t}' for b in ('ra1', 'ra1h', 'ra2', 'ra2h', 'rax') for t in ('', 't')])},{{opacity:0,duration:.35,ease:'power2.inOut'}},{r3(ts('тогда') - .2)});")
CK = (540, 712)
ticks = ''.join(f'<line x1="{120 + 82 * math.sin(math.radians(a)):.1f}" y1="{120 - 82 * math.cos(math.radians(a)):.1f}" '
                f'x2="{120 + (70 if a % 90 else 64) * math.sin(math.radians(a)):.1f}" y2="{120 - (70 if a % 90 else 64) * math.cos(math.radians(a)):.1f}" '
                f'stroke="{INK}" stroke-width="{5 if a % 90 == 0 else 3}" stroke-linecap="round"/>' for a in range(0, 360, 30))
ck_svg = (f'<svg class="cink" viewBox="0 0 240 240"><circle cx="120" cy="120" r="96" fill="none" stroke="{INK}" stroke-width="6"/>{ticks}'
          f'<line id="hh" x1="120" y1="120" x2="120" y2="74" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
          f'<line id="mh" x1="120" y1="120" x2="120" y2="44" stroke="{RED}" stroke-width="6" stroke-linecap="round"/>'
          f'<circle cx="120" cy="120" r="8" fill="{INK}"/></svg>')
slot('ck', *CK, 250, 250, 2, ck_svg, cls='print paper')
emerge_to('ck', *CK, 1, r3(ts('хватило') - .45), rz0=10, first=True)
ripple(*CK, 185, r3(ts('хватило') - .25), seed=5)
float_('ckp', ts('хватило') + .5, amp=4, rot=.8, per=2.2)
t_spin = r3(ts('времени') - .15)
js.append(f"tl.fromTo('#mh',{{rotation:0}},{{rotation:720,duration:1.7,ease:'power1.inOut',svgOrigin:'120 120'}},{t_spin});")
js.append(f"tl.fromTo('#hh',{{rotation:0}},{{rotation:60,duration:1.7,ease:'power1.inOut',svgOrigin:'120 120'}},{t_spin});")
exit_behind('ck', r3(ts('claude', 2) - .25))

# --- 26,2–33,5 с. «Claude остался внутри компании, а 30 ноября вышел ChatGPT и за 5 дней набрал миллион»
exit_behind('cc', r3(ts('остался') - .1), dur=.9)
t_g2 = ts('chatgpt', 2)
stamp('st30', '30.11.2022', 545, 700, -3, ts('30') - .05, t_g2 - .5, fs=84)
slot('cg', *TOP, CW, 210, 2, nm('ChatGPT'), cls='print paper')
emerge_to('cg', *TOP, 1, t_g2 - .45, rz0=10, first=True)
ripple(*TOP, 200, t_g2 - .25, seed=6)
float_('cgp', t_g2 + .5, amp=5, rot=.8, per=2.5)
glide_to('cg', *COL1, SC2, 0, r3(ts('за') - .55))
CT = (540, 720)
slot('ct', *CT, 600, 240, -1, '<div class="cnt"><b id="cnum">0</b><span>за 5 дней</span></div>', cls='print paper')
emerge_to('ct', *CT, 1, r3(ts('5') - .25), rz0=-8, first=True)
ripple(*CT, 330, r3(ts('5') - .05), seed=8)
float_('ctp', ts('5') + .7, amp=4, rot=.5, per=2.4)
js.append(f"{{ const o = {{v:0}}, el = document.getElementById('cnum'); tl.to(o, {{v:1000000, duration:.65, ease:'power2.out', "
          f"onUpdate(){{ el.textContent = Math.round(o.v).toLocaleString('ru-RU'); }}}}, {r3(ts('миллион') - .3)}); }}")

# --- 33,7–36,3 с. «Claude показали только в марте 2023 года»: карточка Claude возвращается из-за головы, на неё штамп
t_c3 = ts('claude', 3)
exit_behind('ct', r3(t_c3 - .2), dur=.5)   # миллион держится на экране ~0,8 с
CC3 = (335, 735)   # карточка левее центра, справа от неё штамп, чтобы штамп не закрывал имя
emerge_to('cc', *CC3, 1, r3(t_c3 + .05), rz0=-10)
ripple(*CC3, 200, r3(t_c3 + .25), seed=9)
stamp('st23', 'МАРТ 2023', 737, 728, -6, ts('2023') - .05, ts('позже') - .1, fs=50)

# --- 36,7–42,7 с. «Позже Дарио признал… отдали лидерство среди обычных пользователей»
glide_to('cc', *L_, 1, -3, r3(ts('позже') - .05))
glide_to('cg', *R_, 1, 3, r3(ts('позже') + .1), dur=1.0)
D2 = (178, 1060)
slot('cd2', *D2, CW, CH, -3, dario_inner('pd2', ts('дарио', 1) - .2, file='dario2.jpg', pos='55% 25%'), cls=DCLS2)
emerge_to('cd2', *D2, SC2, r3(ts('дарио', 1) - .2), rz0=-12, first=True)
ripple(*D2, 140, ts('дарио', 1), seed=10)
float_('cd2p', ts('дарио', 1) + .8, amp=4, rot=.8, per=2.3)
tid = tag('лидерство', 300, 622, -2, ts('лидерство'), te('лидерство') - ts('лидерство'), fs=50)
js.append(f"gsap.set('#{tid}',{{color:'{RED}'}});")
js.append(f"tl.to('#{tid}',{{x:460,rotation:4,duration:.9,ease:'power2.inOut'}},{r3(ts('среди'))});")

# --- 42,7–46,5 с. «Перешли тому, кто пользуется Claude и не знает эту историю»: всё уходит за голову, кисть рисует самолётик
t_end = r3(ts('перешли') - .2)
exit_behind('cc', t_end); exit_behind('cg', t_end + .08); exit_behind('cd2', t_end + .16)
js.append(f"tl.to('#{tid}',{{opacity:0,duration:.3,ease:'power2.inOut'}},{t_end});")
PL = []
brush('pl1', 'M420 720 L660 610 L596 792 L556 712 Z', RED, 8, ts('перешли'), .6, into=PL)
brush('pl2', 'M556 712 L660 610', RED, 8, ts('перешли') + .6, .25, into=PL)
BR.append(f'<g id="plane">{"".join(PL)}</g>')
js.append(f"tl.to('#plane',{{y:-8,duration:.75,ease:'sine.inOut',yoyo:true,repeat:1}},{r3(ts('перешли') + .9)});")
js.append(f"tl.to('#plane',{{x:300,y:-170,scale:.45,opacity:0,duration:.9,ease:'power2.in',transformOrigin:'50% 50%'}},{r3(max(ts('перешли') + 2.45, ts('историю') - .4))});")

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
.ln{{position:absolute;left:0;right:40px;text-align:center;white-space:pre;line-height:1;font-weight:400;letter-spacing:-.01em;color:{INK}}}
.ln b{{font-weight:700}}.ln .in{{display:inline-block}}.ch{{opacity:0}}
.slot{{position:absolute;transform-origin:50% 50%}}.nm{{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:{INK};line-height:1}}.nm b{{font-weight:700;letter-spacing:-.01em}}.nm span{{font-weight:400;font-size:42px}}.ghost{{position:absolute;box-sizing:border-box;border:4px dashed #A8A8A8;background:rgba(255,255,255,.35);opacity:0}}.ghost .nm{{color:#A0A0A0}}.cnt{{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;line-height:1;color:{INK}}}.cnt b{{font-weight:700;font-size:104px;letter-spacing:-.02em;font-variant-numeric:tabular-nums}}.cnt span{{font-weight:500;font-size:40px;color:#6E6E6E}}.pcap{{position:absolute;left:18px;right:18px;bottom:12px;text-align:center;line-height:1}}.pcap b{{display:block;font:700 30px/1 AV;color:{INK};margin-bottom:6px;letter-spacing:-.01em}}.pcap span{{display:block;font:500 13px/1 AV;color:#8A8A8A;white-space:nowrap}}.crd{{position:absolute;left:18px;right:18px;bottom:8px;font:500 17px/1 AV;color:#8A8A8A;text-align:center;white-space:nowrap}}#bfade{{position:absolute;inset:0;background:linear-gradient(to bottom,rgba(242,242,242,0) 1560px,{BG} 1770px)}}.slot .print{{left:0;top:0;width:100%;height:100%}}
.plt{{width:100%;height:100%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:78px;line-height:1;letter-spacing:-.01em;color:{INK}}}
.rip{{position:absolute;overflow:visible;opacity:0}}.rip path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
.orb{{position:absolute;left:0;top:0;width:0;height:0}}.oc{{position:absolute;left:0;top:0;font-weight:700;font-size:66px;line-height:1;white-space:pre;color:{RED};opacity:0}}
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
.stamp{{position:absolute;translate:-50% -50%;white-space:nowrap;color:{RED};border:7px solid {RED};padding:10px;opacity:0;mix-blend-mode:multiply}}
.stamp div{{border:3px solid {RED};padding:6px 34px 10px;font-weight:700;line-height:1;letter-spacing:.01em}}
#ink{{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:visible}}#ink path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
#credit{{position:absolute;left:420px;right:150px;top:1440px;font:500 20px/1.3 AV;color:#7A7A7A;opacity:0}}"""
body_html = ('<div id="grid"></div><div id="back">' + '\n'.join(body_back) + '</div>'
             f'<div id="person" class="pose"><video id="sil" class="full" src="media/head_cut.webm" data-start="0" data-duration="{DUR}" data-media-start="0" data-track-index="1" muted playsinline></video>'
             f'<video id="face" class="full" src="media/head_cut2.webm" data-start="0" data-duration="{DUR}" data-media-start="0" data-track-index="2" muted playsinline></video></div>'
             '<div id="vign"></div><div id="bfade"></div>'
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
function orbit(o){{
  const F = [...document.querySelectorAll('#oF .oc')], B = [...document.querySelectorAll('#oB .oc')];
  const ws = F.map(el => box(el).w), tot = ws.reduce((a, b) => a + b, 0); let c = -tot / 2;
  const off = ws.map(w => {{ const m = c + w / 2; c += w; return m / o.R; }});
  const st = {{a:o.a0, f:0}};
  const draw = () => {{ for (let i = 0; i < F.length; i++) {{
    const th = st.a * Math.PI / 180 + off[i], s = Math.sin(th), co = Math.cos(th);
    const x = o.cx + o.R * s, y = o.cy + o.tilt * co, sc = .82 + .18 * (co + 1) / 2, sx = Math.max(.2, Math.abs(co)) * sc;
    const rot = Math.atan2(-o.tilt * s, o.R * co) * 180 / Math.PI + (co < 0 ? 180 : 0);
    const tr = `translate(${{x}}px,${{y}}px) translate(-50%,-50%) rotate(${{rot.toFixed(2)}}deg) scale(${{sx.toFixed(3)}},${{sc.toFixed(3)}})`;
    F[i].style.transform = tr; B[i].style.transform = tr;
    F[i].style.opacity = (st.f * Math.min(1, Math.max(0, (co - .1) * 4))).toFixed(3);   // буква гаснет, поворачиваясь боком: ушла за голову
    B[i].style.opacity = 0; }} }};   // задняя половина кольца не видна: тонкие обрывки букв справа от головы выглядели как мусор
  tl.to(st, {{a:o.a1, duration:o.t1 - o.t0, ease:'sine.inOut', onUpdate:draw}}, o.t0);
  tl.fromTo(st, {{f:0}}, {{f:1, duration:.25, ease:'power1.out', onUpdate:draw, immediateRender:false}}, o.t0);
  tl.to(st, {{f:0, duration:.25, ease:'power1.in', onUpdate:draw}}, o.t1 - .25);
}}
function build(){{
document.querySelectorAll('.ln').forEach(l => {{ const w = box(l.querySelector('.in')).w; if (w > 820) l.style.fontSize = (parseFloat(getComputedStyle(l).fontSize) * 820 / w).toFixed(1) + 'px'; }});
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
orbit({json.dumps(ORB)});
}}"""
doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=1080, height=1920">
<title>Появление Claude</title><script src="vendor/gsap.min.js"></script><style>{FONTS}html,body,#root{{background:{BG}}}{css}</style></head><body>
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
