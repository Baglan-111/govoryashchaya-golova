#!/bin/zsh
# prep_head4.sh <head.mp4> <out_prefix>: маска без кресла v3 (07.12.2026): частота кадров берётся из файла (в v2 было жёстко -r 30 при видео 25 к/с — маска уезжала по времени и резала лицо). Из маски person_mask (<out_prefix>-mask0.mp4, если уже есть — берётся готовая):
# ядро >235 → 6 эрозий (рвут перемычки к креслу) → только область, связанная с телом у нижнего края (keep_body.py) → 8 дилатаций, размытие
# → min с исходной маской (мягкий край волос сохраняется). Потом вырезка с альфой.
set -e
IN=$1; OUT=$2; D=${0:a:h}
[ -f "$OUT-mask0.mp4" ] || "$D/bin/person_mask" "$IN" "$OUT-mask0.mp4" > /dev/null
read W H <<< $(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 "$OUT-mask0.mp4" | tr ',' ' ')
FPS=$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate -of csv=p=0 "$OUT-mask0.mp4")
ffmpeg -v error -i "$OUT-mask0.mp4" -vf "format=gray,lut=y='if(gt(val,235),255,0)',erosion,erosion,erosion,erosion,erosion,erosion" -f rawvideo -pix_fmt gray - \
 | python3 "$D/keep_body.py" $W $H \
 | ffmpeg -v error -y -f rawvideo -pix_fmt gray -s ${W}x$H -r "$FPS" -i - -c:v ffv1 "$OUT-core.mkv"
ffmpeg -v error -y -i "$OUT-mask0.mp4" -i "$OUT-core.mkv" -filter_complex "[0:v]format=gray[o];[1:v]format=gray,dilation,dilation,dilation,dilation,dilation,dilation,dilation,dilation,gblur=sigma=2[k];[o][k]blend=all_mode=darken,format=gray" -c:v libx264 -crf 12 -pix_fmt yuv420p "$OUT-mask.mp4"
ffmpeg -v error -y -i "$IN" -i "$OUT-mask.mp4" -filter_complex "[1:v]format=gray,gblur=sigma=1.5[m];[0:v][m]alphamerge,format=yuva420p" -c:v libvpx-vp9 -b:v 6M -auto-alt-ref 0 -row-mt 1 "$OUT-cut.webm"
echo "ok $OUT-cut.webm"
