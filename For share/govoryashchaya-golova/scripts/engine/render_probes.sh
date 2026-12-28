#!/bin/zsh
# render_probes.sh <spec.json> <tag> [styles…]: собрать, проверить и отрендерить пробы; звук −14 LUFS; новый файл рядом, старый → -rN.
set -e
R=${0:a:h:h}; SPEC=$1; TAG=$2; shift 2
STYLES=("$@"); (( $#STYLES )) || STYLES=(collage mono face split)
N=(collage 1 mono 2 face 3 split 4)
typeset -A NUM; NUM=($N)
cd $R
for s in $STYLES; do
  D=probes/${TAG}_$s; OUTF=out/probe-${NUM[$s]}-$s-$TAG.mp4
  python3 tools/build_probes.py $SPEC $s $D
  npx --yes hyperframes@0.10.12 lint $D 2>&1 | grep -E "error\(s\)" || true
  if [ -f $OUTF ]; then k=1; while [ -f ${OUTF:r}-r$k.mp4 ]; do k=$((k+1)); done; mv $OUTF ${OUTF:r}-r$k.mp4; fi
  npx --yes hyperframes@0.10.12 render $D --fps 25 -o $R/$D/raw.mp4 > $D/render.log 2>&1 || { tail -20 $D/render.log; exit 1; }
  python3 tools/finish_audio.py $D/raw.mp4 $D/media/voice.wav $OUTF
done
