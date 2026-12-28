#!/bin/zsh
# sheet.sh <out.jpg> <times> <video…>: контактный лист — строка на ролик, кадры в моменты times ("0.1 0.8 1.6").
set -e
OUT=$1; TIMES=(${=2}); shift 2
TMP=$(mktemp -d); r=0
for v in "$@"; do
  c=0; for t in $TIMES; do ffmpeg -v error -y -ss $t -i $v -frames:v 1 -vf "scale=270:-1,drawtext=text='$t':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5" $TMP/r${r}_$c.png; c=$((c+1)); done
  ffmpeg -v error -y $(for k in $(seq 0 $((c-1))); do echo -i $TMP/r${r}_$k.png; done) -filter_complex "hstack=$c" $TMP/row$r.png
  r=$((r+1))
done
if [ $r -gt 1 ]; then ffmpeg -v error -y $(for k in $(seq 0 $((r-1))); do echo -i $TMP/row$k.png; done) -filter_complex "vstack=$r" -q:v 3 $OUT; else ffmpeg -v error -y -i $TMP/row0.png -q:v 3 $OUT; fi
rm -rf $TMP; echo $OUT
