#!/usr/bin/env bash
set -euo pipefail
SAMPLES="${SAMPLES:-12}"
PCT="${PCT:-75}"
FPS="${FPS:-24}"
STEP="${STEP:-1}"
echo "=== NANO: JALAN TERAKHIR — Render di GitHub Codespace ==="
echo "CPU cores: $(nproc) | SAMPLES=$SAMPLES | PCT=$PCT | FPS=$FPS | STEP=$STEP"
mkdir -p frames
python3 render_njt.py --out frames --start 0 --end 3599 --step "$STEP" --fps "$FPS" --samples "$SAMPLES" --pct "$PCT"
OUT_FPS=$((FPS / STEP))
ffmpeg -y -framerate "$OUT_FPS" -pattern_type glob -i 'frames/*.jpg' \
  -i njt_master_audio.mp3 \
  -vf "subtitles=subtitles.srt:force_style='FontName=DejaVu Sans,FontSize=20,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00000000&,Outline=2,MarginV=36',\
fade=t=in:st=0:d=1.2,fade=t=out:st=145.5:d=4.5,\
drawtext=text='Balapan liar bukan soal siapa yang tercepat.':fontcolor=white:fontsize=34:x=(w-text_w)/2:y=(h-text_h)/2-28:enable='between(t,140,148.5)':alpha='if(lt(t,142),(t-140)/2,if(gt(t,146.5),(148.5-t)/2,1))',\
drawtext=text='Tapi siapa yang masih bisa pulang.':fontcolor=#ffd23f:fontsize=36:x=(w-text_w)/2:y=(h-text_h)/2+28:enable='between(t,141.2,148.5)':alpha='if(lt(t,143.2),(t-141.2)/2,if(gt(t,146.5),(148.5-t)/2,1))'" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart \
  nano_jalan_terakhir_final.mp4
ls -lh nano_jalan_terakhir_final.mp4
gh release create "v1-$(date +%s)" nano_jalan_terakhir_final.mp4 --title "NANO: Jalan Terakhir (Final)" --notes "Neon-Noir 3D Action-Drama | Rendered on GitHub Codespace" || true
