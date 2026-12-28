import os
"""rvm.py <head.mp4> <out-alpha.mkv> [ratio]: альфа Robust Video Matting (rvm_mobilenetv3, ~/models/rvm, скачана 08.12 с «да» автора).
Модель рекуррентная: кадры идут по порядку, состояние переносится, поэтому край стабилен во времени.
Пишет только альфу (gray, ffv1, без потерь). Первые 25 кадров прогоняются дважды, чтобы состояние успело сойтись."""
import subprocess, sys, numpy as np, onnxruntime as ort
SRC, OUT = sys.argv[1], sys.argv[2]; RATIO = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
W, H = 1080, 1920
s = ort.InferenceSession(os.environ.get('RVM_MODEL', os.path.expanduser('~/models/rvm/rvm_mobilenetv3_fp32.onnx')), providers=['CoreMLExecutionProvider', 'CPUExecutionProvider'])
def frames():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
dr = np.array([RATIO], np.float32)
def run(f):
    global rec
    x = (f.astype(np.float32) / 255).transpose(2, 0, 1)[None]
    fgr, pha, *rec = s.run(None, {'src': x, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3], 'downsample_ratio': dr})
    return (np.clip(pha[0, 0], 0, 1) * 255 + 0.5).astype(np.uint8)
warm = []
for i, f in enumerate(frames()):
    warm.append(f.copy())
    if i >= 24: break
for f in warm: run(f)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{W}x{H}', '-r', '25', '-i', '-', '-c:v', 'ffv1', OUT], stdin=subprocess.PIPE)
n = 0
for f in frames():
    enc.stdin.write(run(f).tobytes()); n += 1
    if n % 200 == 0: print(n, flush=True)
enc.stdin.close(); enc.wait(); print('кадров', n, '→', OUT)
