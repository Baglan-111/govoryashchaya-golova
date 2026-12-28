#!/usr/bin/env python3
"""twin_list.py [--all] [--previews <папка>]: свои двойники HeyGen — ID образа и голоса для settings.json (только чтение, ничего не создаёт).

GET /v3/avatars/looks?ownership=private&avatar_type=digital_twin (docs: developers.heygen.com/docs/avatar-looks).
--all: все свои образы, не только digital twin. --previews: скачать превью как <папка>/<номер>.jpg (имена двойников бывают одинаковыми). Ключ: HEYGEN_API_KEY (env или ~/.zshrc), не печатается.
"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from twin_create import api, api_key

key = api_key()
q = 'ownership=private&limit=50' + ('' if '--all' in sys.argv else '&avatar_type=digital_twin')
looks, token = [], None
while True:
    r = api('GET', '/v3/avatars/looks?' + q + (f'&token={token}' if token else ''), key)
    if 'data' not in r:
        sys.exit(f'HeyGen ответил без data: {json.dumps(r, ensure_ascii=False)[:400]}')
    looks += r['data'] or []
    token = r.get('next_token')
    if not r.get('has_more') or not token:
        break
if not looks:
    sys.exit('своих двойников нет: создай twin_create.py или в кабинете HeyGen (или запусти с --all)')
prev = sys.argv[sys.argv.index('--previews') + 1] if '--previews' in sys.argv else None
if prev:
    os.makedirs(os.path.expanduser(prev), exist_ok=True)
for i, x in enumerate(looks, 1):
    row = {'n': i, 'avatar_id': x.get('id'), 'voice_id': x.get('default_voice_id'), 'name': x.get('name'),
           'type': x.get('avatar_type'), 'status': x.get('status'), 'engines': x.get('supported_api_engines')}
    if prev and x.get('preview_image_url'):
        pic = os.path.join(os.path.expanduser(prev), f'{i}.jpg')
        ok = subprocess.run(['curl', '-fsSL', '-o', pic, x['preview_image_url']]).returncode == 0
        if ok and open(pic, 'rb').read(4) == b'\x89PNG':   # HeyGen отдаёт и JPEG, и PNG
            os.replace(pic, pic[:-4] + '.png'); pic = pic[:-4] + '.png'
        row['preview_file'] = pic if ok else 'не скачалось'
    else:
        row['preview'] = x.get('preview_image_url')
    print(json.dumps(row, ensure_ascii=False))
