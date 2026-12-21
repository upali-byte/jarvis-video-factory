#!/bin/bash
set -euo pipefail
ffmpeg -hide_banner -nostats -xerror -i export/*.mp4 \
  -vf 'blackdetect=d=0.04:pix_th=0.04,freezedetect=n=0.0000001:d=2' \
  -af 'silencedetect=n=-50dB:d=1,ebur128=peak=true:framelog=verbose' \
  -f null - 2>scan.log || { tail -30 scan.log; exit 1; }
tail -16 scan.log
if grep -E 'black_start|freeze_start|silence_start' scan.log; then exit 1; fi
echo 'QA full decode passed'
