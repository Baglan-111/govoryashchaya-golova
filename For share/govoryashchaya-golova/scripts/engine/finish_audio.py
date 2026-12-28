#!/usr/bin/env python3
"""finish_audio.py <video.mp4> <voice.wav> <out.mp4>: заменить звук рендера на голос, выровненный к −14 LUFS.
Голос HeyGen пиковый (пик −3 dBFS при −22 LUFS): одно усиление + лимитер теряет ~2 LU, loudnorm на TP −1,5 не дотягивает.
Поэтому подбираем усиление перед лимитером (−1,2 dBFS) до −14 ± 0,2 LUFS, затем кладём под видео (копия кадров, AAC 192k)."""
import re, subprocess, sys
VID, VOICE, OUT = sys.argv[1:4]
LIM = 'alimiter=limit=0.87:attack=2:release=40:level=false'

def lufs(gain):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', VOICE, '-af',
                        f'volume={gain}dB,{LIM},ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = float(re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', r, re.M)[-1]); p = float(re.findall(r'^\s+Peak:\s+(-?[\d.]+) dBFS', r, re.M)[-1])
    return i, p

base = lufs(0)[0]
lo, hi = -14 - base, -14 - base + 8
for _ in range(12):
    g = (lo + hi) / 2; i, p = lufs(g)
    if abs(i + 14) <= .2: break
    lo, hi = (g, hi) if i < -14 else (lo, g)
dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', VID], capture_output=True, text=True).stdout.strip()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VID, '-i', VOICE, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                '-af', f'volume={g:.2f}dB,{LIM},apad', '-t', dur, '-ac', '2', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k',
                '-movflags', '+faststart', OUT], check=True)
print(f'gain {g:.2f} dB → {i:.1f} LUFS, peak {p:.1f} dBFS → {OUT}')
