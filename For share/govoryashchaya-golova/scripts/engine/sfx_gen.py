"""sfx_gen.py <out_dir> — генерация звуков Stable Audio 3 Small SFX (MLX) на Mac.
Запуск: ~/models/stable-audio/.venv/bin/python tools/sfx_gen.py sound/gen
"""
import sys, os, numpy as np, soundfile as sf
from mlx_audio.music.utils import load_model
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
M = load_model(os.path.expanduser('~/models/stable-audio/sa3-sfx'))
NEG = 'loud, harsh, click, whoosh, swoosh, distortion, voice, speech'
SOUNDS = {
  'paper_in':  ('a single sheet of paper gently placed and slid onto a wooden desk, close, soft, dry, quiet foley', 1.4),
  'paper_out': ('a sheet of paper softly lifted and slid away across a desk, gentle paper rustle, quiet foley', 1.2),
  'marker':    ('soft felt-tip marker drawing a slow circle on paper, gentle, quiet, close foley', 1.0),
  'stamp':     ('a rubber stamp softly pressed onto paper on a wooden desk, muffled low thud, close, quiet foley', 1.0),
  'room':      ('quiet empty room tone, very soft air, calm indoor ambience, no events', 16.0),
  'riser':     ('soft warm airy synth swell slowly rising, gentle tension build, smooth fade in, ambient', 2.5),
  'bed':       ('calm minimal ambient music, soft warm piano and pad, slow, documentary underscore', 16.0),
}
for name, (prompt, dur) in SOUNDS.items():
    for seed in (1, 2):
        r = next(M.generate(prompt, duration=dur, seed=seed, negative_prompt=NEG))
        a = np.asarray(r.audio)
        p = f'{OUT}/{name}_s{seed}.wav'
        sf.write(p, a, r.sample_rate)
        print(name, seed, a.shape, r.sample_rate, f'{r.processing_time_seconds:.1f}s', flush=True)
