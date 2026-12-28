"""MatAnyone 2 по видео потоком (без загрузки всех кадров в память).
Запуск: ~/models/matanyone2-src/.venv/bin/python tools/ma2.py <video> <mask0.png> <out_pha.mkv> [max_frames] [scale]
Альфа пишется серым ffv1. scale<1 — считать в уменьшенном размере и растянуть альфу обратно.
"""
import sys, os, subprocess, time
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.expanduser('~/models/matanyone2-src/repo'))
from PIL import Image
from matanyone2.inference.inference_core import InferenceCore
from matanyone2.utils.get_default_model import get_matanyone2_model
from matanyone2.utils.inference_utils import gen_dilate, gen_erosion

vid, mpath, out = sys.argv[1:4]
NMAX = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
SC = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
W, H = 1080, 1920
w, h = (int(W*SC)//16*16, int(H*SC)//16*16) if SC < 1 else (W, H)
dev = torch.device('mps')
ck = os.path.expanduser('~/models/matanyone2-src/repo/pretrained_models/matanyone2.pth')
model = get_matanyone2_model(ck, dev)
proc = InferenceCore(model, cfg=model.cfg)

m = np.array(Image.open(mpath).convert('L'))
m = np.where(m > 127, 255, 0).astype(np.uint8)
m = gen_erosion(gen_dilate(m, 10, 10), 10, 10)
mt = torch.from_numpy(m).float().to(dev)
if (w, h) != (W, H):
    mt = F.interpolate(mt[None, None], size=(h, w), mode='nearest')[0, 0]

rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', vid, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{W}x{H}', '-r', '25', '-i', '-',
                       '-c:v', 'ffv1', out], stdin=subprocess.PIPE)
NW = 10
t0 = time.time(); i = 0
with torch.inference_mode():
    while i < NMAX:
        buf = rd.stdout.read(W*H*3)
        if len(buf) < W*H*3: break
        img = torch.from_numpy(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()).permute(2, 0, 1).float().to(dev) / 255.
        if (w, h) != (W, H):
            img = F.interpolate(img[None], size=(h, w), mode='area')[0]
        if i == 0:
            proc.step(img, mt, objects=[1])
            for _ in range(NW):
                prob = proc.step(img, first_frame_pred=True)
        else:
            prob = proc.step(img)
        a = proc.output_prob_to_mask(prob)
        if (w, h) != (W, H):
            a = F.interpolate(a[None, None], size=(H, W), mode='bilinear', align_corners=False)[0, 0]
        wr.stdin.write((a.clamp(0, 1)*255).round().byte().cpu().numpy().tobytes())
        i += 1
        if i % 50 == 0:
            print(i, f'{(time.time()-t0)/i:.2f}s/frame', flush=True)
rd.kill(); wr.stdin.close(); wr.wait()
print('done', i, f'{time.time()-t0:.0f}s')
