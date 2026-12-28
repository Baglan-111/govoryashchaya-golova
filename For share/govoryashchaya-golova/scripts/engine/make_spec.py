#!/usr/bin/env python3
"""make_spec.py <work_dir> <display_text> <dur> <out_spec.json> [--fake]

Данные для проб и сборки: какие слова сценария на экране и когда они звучат.
Текст на экране берём из сценария (Claude, ChatGPT, 2021-м), время из Whisper по озвучке, где те же слова
записаны словами («Клод», «Чат Джи Пи Ти»). Сценарий → токены озвучки (SUB), токены озвучки ↔ слова Whisper
(difflib по первым 5 буквам), пропуски Whisper интерполируются между соседями.
--fake: синтетическое время слов (проверка вёрстки на старом рендере, губы и голос не совпадут).
В <work_dir>: head.mp4 (рендер HeyGen), head-cut.webm (вырезка с альфой), voice_raw.wav, words.json, track.jsonl."""
import difflib, json, re, statistics as st, subprocess, sys
from pathlib import Path

WD, TEXT, DUR, OUT = Path(sys.argv[1]).resolve(), sys.argv[2], float(sys.argv[3]), Path(sys.argv[4])
FAKE = '--fake' in sys.argv
# как слово сценария звучит в озвучке (по tts.txt)
SUB = {'claude': 'клод', 'chatgpt': 'чат джи пи ти', 'openai': 'оупен эй ай', 'anthropic': 'антропик',
       '2021м': 'двадцать первом году', '2021': 'двадцать первом', '2022': 'двадцать второго', '2023': 'двадцать третьего', '30': 'тридцатого', '5': 'пять', 'изза': 'из за', '2022го': 'двадцать второго года', '2023го': 'двадцать третьего года'}
LAT = {'claude': 'клод', 'chatgpt': 'чат', 'openai': 'оупен', 'anthropic': 'антропик', 'gpt': 'джи', '2021': 'двадцать', 'амадеи': 'амодеи', '2022': 'двадцать', '2023': 'двадцать', '30': 'тридцатого', '5': 'пять', 'клода': 'клод', 'клодом': 'клод'}  # Whisper пишет латиницей
norm = lambda t: re.sub(r'[^а-яa-z0-9]', '', t.lower().replace('ё', 'е'))
key = lambda t: LAT.get(norm(t), norm(t))[:5]

W = json.load(open(WD / 'words.json'))
disp = TEXT.split()
if FAKE:   # синтетическое время: слово озвучки ∝ числу гласных, 2,46 слова/с, пауза 0,25 с после точки
    times, t = [], 0.05
    for d in disp:
        toks = SUB.get(norm(d), d).split(); a = t
        for x in toks:
            t += .16 + .11 * max(1, len(re.findall('[аеёиоуыэюяaeiou]', x.lower())))
        times.append((a, t)); t += .04 + (.25 if d[-1] in '.?!' else 0)
else:
    tts = [(i, t) for i, d in enumerate(disp) for t in SUB.get(norm(d), d).split()]
    sm = difflib.SequenceMatcher(a=[key(t) for _, t in tts], b=[key(w['word']) for w in W], autojunk=False)
    tm = [None] * len(tts)
    for a0, b0, n in sm.get_matching_blocks():
        for k in range(n):
            tm[a0 + k] = (W[b0 + k]['start_ms'] / 1000, W[b0 + k]['end_ms'] / 1000)
    miss_k = {k for k in range(len(tts)) if tm[k] is None}
    miss = [tts[k][1] for k in sorted(miss_k)]
    for k in range(len(tts)):
        if tm[k] is None:
            p = next((tm[j] for j in range(k - 1, -1, -1) if tm[j]), (0, 0))
            q = next((tm[j] for j in range(k + 1, len(tts)) if tm[j]), (p[1] + .3, p[1] + .3))
            tm[k] = (p[1], max(p[1] + .01, q[0]))
    times = []
    for i in range(len(disp)):
        ks = [k for k, (j, _) in enumerate(tts) if j == i]
        hit = [k for k in ks if k not in miss_k]
        # Whisper слил «Чат Джи Пи Ти» в «чат GPT»: время слова — по найденным токенам, без растяжки до следующего слова
        ks = hit or ks
        times.append((tm[ks[0]][0], tm[ks[-1]][1]))
    print('без пары в Whisper:', miss or 'нет')

words = [{'t': d, 's': round(a, 3), 'e': round(b, 3)} for d, (a, b) in zip(disp, times) if a < DUR - .1]
sent, a = [], 0
for i, w in enumerate(words):
    if w['t'][-1] in '.?!' or i == len(words) - 1:
        sent.append([a, i + 1]); a = i + 1
R = [json.loads(l) for l in open(WD / 'track.jsonl') if l.startswith('{')]
R = [r for r in R if r['t'] < DUR] or R
face = [round(st.median(r[k] for r in R), 1) for k in ('cx', 'cy', 'w')]
# голос пробы: обрезка по длине пробы с мягким концом
OUT.parent.mkdir(parents=True, exist_ok=True)
vp = OUT.parent / f'{OUT.stem}_voice.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', WD / 'voice_raw.wav', '-t', str(DUR),
                '-af', f'afade=t=out:st={DUR - .25}:d=0.25', str(vp)], check=True)
spec = {'media': {'head': str(WD / 'head.mp4'), 'cut': str(WD / 'head-cut.webm'), 'voice': str(vp),
                  'study': str(WD.parent / 'study.jpg')},
        'face': face, 'dur': DUR, 'fake': FAKE, 'words': words, 'sent': sent}
OUT.write_text(json.dumps(spec, ensure_ascii=False, indent=1))
print('слов', len(words), 'предложений', len(sent), 'лицо', face)
print(' '.join(f"{w['t']}@{w['s']:.2f}" for w in words))
