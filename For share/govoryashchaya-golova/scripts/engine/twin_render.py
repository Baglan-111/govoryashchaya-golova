#!/usr/bin/env python3
"""Render a script with the HeyGen twin: POST /v3/videos type=avatar, poll, download.

Usage: twin_render.py --engine avatar_iii|avatar_iv --script script.txt --out dir --avatar <look_id> --voice <voice_id> [--yes]
look_id and voice_id come from twin_create.py (state.json); env TWIN_AVATAR_ID / TWIN_VOICE_ID work too.
State (video_id) is kept in <out>/render.json, so a rerun polls instead of paying twice.
Money: the POST runs only with --yes. Key: HEYGEN_API_KEY (env or ~/.zshrc), never printed.
"""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from twin_create import api, api_key



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', required=True, choices=['avatar_iii', 'avatar_iv', 'avatar_v',
                                                        'heygen-avatar-6', 'heygen-avatar-6-turbo'])
    ap.add_argument('--script', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--avatar', default=os.environ.get('TWIN_AVATAR_ID'), help='look_id of the twin')
    ap.add_argument('--voice', default=os.environ.get('TWIN_VOICE_ID'), help='voice_id of the twin')
    ap.add_argument('--yes', action='store_true')
    a = ap.parse_args()
    if not a.avatar or not a.voice:
        sys.exit('need --avatar and --voice (or TWIN_AVATAR_ID / TWIN_VOICE_ID): ids from twin_create.py state.json')

    key = api_key()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    st_path = out / 'render.json'
    st = json.loads(st_path.read_text()) if st_path.exists() else {}
    text = ' '.join(Path(a.script).read_text().split())

    if not st.get('video_id'):
        if not a.yes:
            sys.exit('stop before paid render: rerun with --yes')
        body = {
            'type': 'avatar', 'avatar_id': a.avatar, 'script': text, 'voice_id': a.voice,
            'title': f'twin test {a.engine}', 'engine': {'type': a.engine},
            'resolution': '1080p', 'aspect_ratio': '9:16',
            'voice_settings': {'speed': 1.0, 'engine_settings': {
                'engine_type': 'heygen_voice', 'model': 'heygen-voice-1'}},
        }
        idem = 'render-' + hashlib.sha256((a.engine + text).encode()).hexdigest()[:32]
        bal = api('GET', '/v3/users/me', key).get('data', {}).get('wallet', {}).get('remaining_balance')
        print('balance before:', bal, flush=True)
        res = api('POST', '/v3/videos', key, body, idem=idem)
        st['create_response'] = res
        st_path.write_text(json.dumps(st, ensure_ascii=False, indent=2))
        vid = (res.get('data') or {}).get('video_id')
        if not vid:
            sys.exit(f'create failed: {res}')
        st['video_id'] = vid
        st_path.write_text(json.dumps(st, ensure_ascii=False, indent=2))
    print('video_id:', st['video_id'], flush=True)

    for _ in range(120):
        d = api('GET', f"/v3/videos/{st['video_id']}", key).get('data') or {}
        status = d.get('status')
        print('status:', status, flush=True)
        if status in ('completed', 'failed'):
            st['video'] = d
            st_path.write_text(json.dumps(st, ensure_ascii=False, indent=2))
            break
        time.sleep(20)
    if st.get('video', {}).get('status') != 'completed':
        sys.exit(f"render not completed: {st.get('video')}")
    mp4 = out / f'twin_{a.engine}.mp4'
    subprocess.run(['curl', '-sSL', '-o', str(mp4), st['video']['video_url']], check=True)
    bal = api('GET', '/v3/users/me', key).get('data', {}).get('wallet', {}).get('remaining_balance')
    print('saved:', mp4, 'duration:', st['video'].get('duration'), 'balance after:', bal, flush=True)


if __name__ == '__main__':
    main()
