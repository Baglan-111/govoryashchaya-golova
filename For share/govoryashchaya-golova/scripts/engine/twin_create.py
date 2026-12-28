#!/usr/bin/env python3
"""Create a HeyGen Digital Twin from a training video and get the consent link.

Steps (each result saved to state.json, so a rerun resumes instead of paying twice):
  1. direct upload: POST /v3/assets/direct-uploads -> PUT to S3 -> POST /v3/assets/{id}/complete (free);
  2. POST /v3/avatars type=digital_twin (paid, ~$2.13) with an Idempotency-Key;
  3. POST /v3/avatars/{group_id}/consent -> link valid 24 h;
  4. poll GET /v3/avatars/looks/{look_id} until status leaves processing.

Money: step 2 runs only with --yes. Key: HEYGEN_API_KEY (env or ~/.zshrc), never printed.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

API = 'https://api.heygen.com'


def api_key():
    k = os.environ.get('HEYGEN_API_KEY')
    if not k:
        rc = Path.home() / '.zshrc'
        m = re.findall(r'^\s*export\s+HEYGEN_API_KEY=["\']?([^"\'\s]+)', rc.read_text(), re.M) if rc.exists() else []
        k = m[-1] if m else None
    if not k:
        sys.exit('HEYGEN_API_KEY not found (env or ~/.zshrc)')
    return k


def api(method, path, key, body=None, idem=None):
    cmd = ['curl', '-sS', '-X', method, API + path, '-H', 'X-Api-Key: ' + key,
           '-H', 'Content-Type: application/json']
    if idem:
        cmd += ['-H', 'Idempotency-Key: ' + idem]
    if body is not None:
        cmd += ['-d', json.dumps(body)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = r.stdout.replace(key, '***')
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        sys.exit(f'HeyGen {method} {path}: non-JSON reply: {out[:500]} {r.stderr.replace(key, "***")[:500]}')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--name', required=True, help='name of the twin in HeyGen')
    ap.add_argument('--state', default='state.json')
    ap.add_argument('--yes', action='store_true', help='allow the paid create call')
    ap.add_argument('--group', help='existing avatar_group_id of the same person: add the twin as a new look')
    a = ap.parse_args()

    key = api_key()
    st_path = Path(a.state)
    st = json.loads(st_path.read_text()) if st_path.exists() else {}
    save = lambda: st_path.write_text(json.dumps(st, ensure_ascii=False, indent=2))
    video = Path(a.video)
    size = video.stat().st_size
    digest = st.get('sha256') or sha256(video)
    st['sha256'] = digest

    me = api('GET', '/v3/users/me', key).get('data', {})
    print('balance before:', me.get('wallet', {}).get('remaining_balance'))

    # 1. upload
    if not st.get('asset_id'):
        init = api('POST', '/v3/assets/direct-uploads', key, {
            'filename': video.name, 'content_type': 'video/mp4', 'size_bytes': size,
            'checksum_sha256': digest}, idem='upload-' + digest[:32])
        d = init.get('data') or {}
        if not d.get('upload_url'):
            sys.exit(f'create upload failed: {init}')
        hdrs = []
        for k, v in (d.get('upload_headers') or {}).items():
            hdrs += ['-H', f'{k}: {v}']
        print('uploading', size, 'bytes ...', flush=True)
        r = subprocess.run(['curl', '-sS', '-f', '-X', 'PUT', d['upload_url'], *hdrs,
                            '--upload-file', str(video)], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'S3 PUT failed: {r.stdout[:500]} {r.stderr[:500]}')
        done = api('POST', f"/v3/assets/{d['asset_id']}/complete", key, {'checksum_sha256': digest})
        if not (done.get('data') or {}).get('asset_id'):
            sys.exit(f'complete failed: {done}')
        st['asset_id'] = done['data']['asset_id']
        save()
    print('asset_id:', st['asset_id'])

    # 2. create twin (paid)
    if not st.get('look_id'):
        if not a.yes:
            sys.exit('stop before paid create: rerun with --yes')
        body = {'type': 'digital_twin', 'name': a.name,
                'file': {'type': 'asset_id', 'asset_id': st['asset_id']}}
        if a.group:
            body['avatar_group_id'] = a.group
        res = api('POST', '/v3/avatars', key, body, idem=f"twin-{a.group or 'new'}-" + digest[:24])
        st['create_response'] = res
        save()
        d = res.get('data') or {}
        item, group = d.get('avatar_item') or {}, d.get('avatar_group') or {}
        if not item.get('id'):
            sys.exit(f'create failed: {res}')
        st.update(look_id=item['id'], group_id=group.get('id') or a.group, voice_id=item.get('default_voice_id'))
        save()
    print('look_id:', st['look_id'], 'group_id:', st['group_id'], 'voice_id:', st['voice_id'])

    # 3. consent link
    grp = api('GET', f"/v3/avatars/{st['group_id']}", key).get('data') or {}
    print('group consent_status:', grp.get('consent_status'))
    if grp.get('consent_status') != 'accepted' and not st.get('consent_url'):
        res = api('POST', f"/v3/avatars/{st['group_id']}/consent", key, {}, idem='consent-' + st['group_id'])
        st['consent_response'] = res
        url = (res.get('data') or {}).get('url')
        if url:
            st['consent_url'] = url
            st['consent_created'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
        save()
    print('consent_url:', st.get('consent_url'))

    me = api('GET', '/v3/users/me', key).get('data', {})
    print('balance after:', me.get('wallet', {}).get('remaining_balance'))

    # 4. poll training
    for _ in range(60):
        res = api('GET', f"/v3/avatars/looks/{st['look_id']}", key)
        d = res.get('data') or {}
        status = d.get('status')
        print('look status:', status, flush=True)
        if status and status != 'processing':
            st['look'] = d
            save()
            break
        time.sleep(20)


if __name__ == '__main__':
    main()
