#!/bin/bash
# Немецкие ролики Reisebüro из украинских: avatar-de.mp4 (субтитры) и paper-de.mp4 (хук).
# Сначала: python3 -I reise_de.py <public/cases/reise> <TMP>. Звук убран: озвучка не нужна.
# Запуск: bash montage.sh <public/cases/reise> <TMP>
set -euo pipefail
R="$1"; T="$2"
ENC=(-c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart -an)

# --- аватар: матовая полоса поверх старых субтитров, немецкие фразы, жёлтая плашка вместо телефона
S=(0.45 2.5 2.5 4.5 4.5 6.0 6.0 8.0 8.0 10.5 10.5 12.1)
F="[0:v]split[base][c];[c]crop=472:68:34:408,boxblur=12:2[bl];[bl][1:v]alphamerge[blm];"
F+="[base][blm]overlay=34:408:enable='gte(t,0.45)'[v0];[v0][2:v]overlay=34:408:enable='gte(t,0.45)'[v1];"
prev=v1
for n in 0 1 2 3 4 5; do
  a=${S[$((n*2))]}; b=${S[$((n*2+1))]}
  F+="[$prev][$((n+3)):v]overlay=34:408:enable='between(t,$a,$b)'[s$n];"; prev=s$n
done
F+="[$prev][9:v]overlay=209:872[out]"
ffmpeg -v error -y -i "$R/avatar.mp4" -loop 1 -i "$T/mask.png" -i "$T/tint.png" \
  -i "$T/sub_0.png" -i "$T/sub_1.png" -i "$T/sub_2.png" -i "$T/sub_3.png" -i "$T/sub_4.png" -i "$T/sub_5.png" \
  -i "$T/pill.png" -filter_complex "$F" -map "[out]" -t 12 "${ENC[@]}" "$R/de/avatar.mp4"

# --- хук: разрыв бумаги (0-3.8 с), немецкая обложка с наездом, вьетнамские планы 8.0-13.3 с, финальная плашка
ffmpeg -v error -y -i "$R/paper.mp4" -loop 1 -framerate 30 -t 3.4 -i "$T/cover.png" -i "$T/cta.png" -filter_complex "
[0:v]trim=0:3.8,setpts=PTS-STARTPTS,fps=30,format=yuv420p[a];
[1:v]scale=1080:1920,zoompan=z='1.25-0.25*on/101':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=540x960:fps=30,trim=0:3.4,setpts=PTS-STARTPTS,format=yuv420p[b];
[0:v]trim=8.0:13.3,setpts=PTS-STARTPTS,fps=30,format=yuv420p[c0];
[c0][2:v]overlay=0:0:enable='gte(t,2.6)'[c];
[a][b]xfade=transition=zoomin:duration=0.3:offset=3.5[ab];
[ab][c]xfade=transition=fade:duration=0.4:offset=6.5[out]" \
  -map "[out]" "${ENC[@]}" "$R/de/paper.mp4"

for v in avatar paper; do
  ffmpeg -v error -y -ss 1.2 -i "$R/de/$v.mp4" -frames:v 1 "$T/$v-poster.png"
  python3 -I -c "import sys;from PIL import Image;Image.open(sys.argv[1]).save(sys.argv[2],quality=80)" "$T/$v-poster.png" "$R/de/$v-poster.webp"
done
echo ok
