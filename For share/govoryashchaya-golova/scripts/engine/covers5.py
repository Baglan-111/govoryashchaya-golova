"""covers5.py — пять композиций обложки «Появление Claude» (1080×1920), рендер headless Chrome.
Общие токены: фон #F2F2F2 с сеткой как в ролике, тушь #0E1116, акцент — красный штамп ролика #E3201B,
подсветка слова #F4B9B6 (маркер из субтитров), Montserrat из скилла reels-cover.
Важное держим в полосе y 280–1640: её видно и в ленте (UI сверху/снизу), и в сетке профиля (обрезка 3:4).
"""
import os, subprocess, sys
W = os.path.join(os.environ.get('REEL_DIR', os.getcwd()), 'work', 'covers'); OUT = os.path.join(os.environ.get('REEL_DIR', os.getcwd()), 'out')
def _assets():
    """Папка assets скилла: рядом со скриптом (движок), из GG_ASSETS или из установленного скилла (копия в tools/ ролика)."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')
    for c in (os.environ.get('GG_ASSETS'), here, os.path.expanduser('~/.claude/skills/govoryashchaya-golova/assets'),
              os.path.expanduser('~/.claude/skills/govoryashchaya-golova/assets')):
        if c and os.path.isdir(c):
            return c
    sys.exit('нет папки assets скилла: задай GG_ASSETS=<путь к assets>')
F = os.path.join(_assets(), 'fonts')
CH = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
BASE = f"""<style>{''.join(f"@font-face{{font-family:M;font-weight:{w};src:url(file://{F}/Montserrat-{w}.ttf)}}" for w in (400,600,700,800,900))}
*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1920px;overflow:hidden;background:#F2F2F2;font-family:M;color:#0E1116;position:relative}}
.grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(120,120,120,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(120,120,120,.16) 1px,transparent 1px);background-size:108px 108px}}
.head{{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:50% 100%}}
.fade{{position:absolute;left:0;right:0;bottom:0;height:820px;background:linear-gradient(to bottom,rgba(242,242,242,0),#F2F2F2 62%)}}
.stamp{{position:absolute;color:#E3201B;border:8px solid #E3201B;padding:10px;font-weight:800;letter-spacing:.02em;mix-blend-mode:multiply;white-space:nowrap}}
.stamp div{{border:3px solid #E3201B;padding:8px 30px 12px;line-height:1}}
.card{{position:absolute;background:#FAFAF7;box-shadow:0 3px 0 #D9D9D9,0 26px 44px rgba(0,0,0,.22);display:flex;flex-direction:column;align-items:center;justify-content:center}}
.tape{{position:absolute;left:50%;top:-20px;width:140px;height:42px;margin-left:-70px;background:rgba(222,220,212,.9);rotate:-3deg}}
.print{{position:absolute;background:#fff;padding:16px 16px 60px;box-shadow:0 3px 0 #D9D9D9,0 26px 44px rgba(0,0,0,.24)}}
.print .img{{width:100%;height:100%;background-size:cover;filter:grayscale(1) contrast(1.18) brightness(1.04)}}
.print b{{position:absolute;left:0;right:0;bottom:14px;text-align:center;font-weight:800;font-size:30px}}
.hl{{background:linear-gradient(transparent 12%,#F4B9B6 12%,#F4B9B6 92%,transparent 92%);padding:0 10px}}
</style><div class="grid"></div>"""
def head(t='3.8', scale=1.0, x=0, y=0): return f'<img class="head" src="file://{W}/head_{t}.png" style="transform:translate({x}px,{y}px) scale({scale})"><div class="fade"></div>'
C = {}
# 1. Штамп: хук крупно сверху, красный штамп «сами отказались» поверх груди (закрывает логотип футболки)
C['1-shtamp'] = BASE + head() + """
<div style="position:absolute;left:72px;right:72px;top:300px;font-weight:900;font-size:92px;line-height:1.02;letter-spacing:-.02em">Claude мог выйти<br><span style="font-weight:600">раньше ChatGPT</span></div>
<div class="stamp" style="left:540px;top:1330px;translate:-50% 0;rotate:-7deg;font-size:70px"><div>САМИ ОТКАЗАЛИСЬ</div></div>"""
# 2. Сравнение: две карточки, как в ролике, со штампами дат; вопрос сверху; голова ниже
C['2-sravnenie'] = BASE + head(scale=.86, y=40) + """
<div style="position:absolute;left:0;right:0;top:290px;text-align:center;font-weight:900;font-size:96px;letter-spacing:-.02em">Кто был первым?</div>
<div class="card" style="left:110px;top:470px;width:400px;height:250px;rotate:-4deg"><div class="tape"></div><b style="font-size:76px;font-weight:800">Claude</b></div>
<div class="card" style="left:570px;top:470px;width:400px;height:250px;rotate:4deg"><div class="tape"></div><b style="font-size:76px;font-weight:800">ChatGPT</b></div>
<div class="stamp" style="left:310px;top:735px;translate:-50% 0;rotate:-6deg;font-size:40px"><div>ЛЕТО 2022</div></div>
<div class="stamp" style="left:770px;top:735px;translate:-50% 0;rotate:5deg;font-size:40px"><div>30.11.2022</div></div>"""
# 3. Досье: лица основателей — люди на обложке цепляют сильнее логотипов
C['3-dosye'] = BASE + head(scale=.78, y=60) + f"""
<div class="print" style="left:96px;top:300px;width:400px;height:470px;rotate:-5deg"><div class="img" style="background-image:url(file://{W}/dario.jpg);background-position:42% 22%"></div><b>Дарио Амодеи</b></div>
<div class="print" style="left:584px;top:300px;width:400px;height:470px;rotate:5deg"><div class="img" style="background-image:url(file://{W}/daniela.jpg);background-position:50% 20%"></div><b>Даниэла Амодеи</b></div>
<div style="position:absolute;left:72px;right:72px;top:830px;text-align:center;font-weight:900;font-size:78px;line-height:1.06;letter-spacing:-.015em">Они <span class="hl">не выпустили</span><br>Claude первым</div>"""
# 4. Крупный план: лицо почти во весь кадр, одно слово-обещание на маркере
C['4-krupno'] = BASE + head(scale=1.5, y=560) + """
<div style="position:absolute;left:72px;right:72px;top:300px;font-weight:600;font-size:88px;line-height:1.1;letter-spacing:-.015em">Claude был готов<br><span class="hl" style="font-weight:900">раньше</span> ChatGPT</div>"""
# 5. Таймлайн: три даты — история читается с превью
dots = [('Лето 2022', 'Claude готов', '#0E1116'), ('30.11.2022', 'ChatGPT вышел', '#0E1116'), ('Март 2023', 'Claude вышел', '#E3201B')]
tl = ''.join(f'<div style="position:absolute;left:{110+i*310}px;top:560px;width:240px;text-align:center"><div style="width:34px;height:34px;border-radius:50%;background:{c};margin:0 auto 22px"></div><div style="font-weight:800;font-size:40px">{d}</div><div style="font-weight:600;font-size:32px;color:#4B5563;margin-top:6px">{t}</div></div>' for i, (d, t, c) in enumerate(dots))
C['5-taymlayn'] = BASE + head(scale=.95, y=60) + f"""
<div style="position:absolute;left:72px;right:72px;top:290px;text-align:center;font-weight:900;font-size:84px;line-height:1.05;letter-spacing:-.015em">Готов раньше.<br><span style="font-weight:600">Вышел позже.</span></div>
<div style="position:absolute;left:230px;right:230px;top:576px;height:4px;background:#0E1116"></div>{tl}"""
for k, h in C.items():
    p = f'{W}/{k}.html'; open(p, 'w').write('<!doctype html><meta charset="utf-8">' + h)
    o = f'{OUT}/cover5-{k}.png'
    subprocess.run([CH, '--headless=new', '--disable-gpu', '--allow-file-access-from-files', '--hide-scrollbars', '--force-device-scale-factor=1',
                    '--window-size=1080,1920', f'--screenshot={o}', '--virtual-time-budget=4000', 'file://' + p], check=True, capture_output=True)
    print(o)
