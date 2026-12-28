#!/bin/zsh
# prep_twin.sh <heygen.mp4> <work_dir>: всё, что нужно пробам и сборке, из рендера HeyGen (бесплатно, локально).
# head.mp4 (кадры рендера), voice_raw.wav, words.json (mlx_whisper large-v3-turbo, ru, слова), head-cut.webm (вырезка с альфой,
# совпадает с head.mp4 пиксель в пиксель), track.jsonl (центр лица по кадрам). Стабилизатор не нужен: рендер HeyGen непрерывный.
set -e
SRC=${1:a}; W=${2:a}; T=${0:a:h}
mkdir -p $W; cd $W
ffmpeg -v error -y -i "$SRC" -map 0:v:0 -an -c copy head.mp4
ffmpeg -v error -y -i "$SRC" -vn -ac 1 -ar 48000 voice_raw.wav
~/.local/bin/mlx_whisper voice_raw.wav --language ru --model mlx-community/whisper-large-v3-turbo --word-timestamps True --output-format json --output-dir . > whisper.log 2>&1
python3 - <<'PY'
import json
d = json.load(open('voice_raw.json'))
w = [{"word": x["word"].strip(), "start_ms": round(x["start"] * 1000), "end_ms": round(x["end"] * 1000), "p": round(x.get("probability", 1), 3)}
     for s in d["segments"] for x in s.get("words", [])]
json.dump(w, open('words.json', 'w'), ensure_ascii=False, indent=0)
print("words", len(w))
PY
zsh $T/prep_head4.sh head.mp4 head
FPS=$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate -of csv=p=0 head.mp4 | python3 -c "from fractions import Fraction;print(float(Fraction(input())))")
$T/bin/face_eyes_mid head.mp4 $FPS > track.jsonl
echo "track frames $(wc -l < track.jsonl) → $W"
