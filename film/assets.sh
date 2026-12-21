#!/bin/bash
set -eu
get() {
  curl --fail --silent --show-error --location --max-time 120 --retry 2 "$1" -o "$2"
}
get https://svs.gsfc.nasa.gov/vis/a000000/a004500/a004530/transect2014_720p30.mp4 canopy.mp4 &
get https://assets.science.nasa.gov/content/dam/science/cds/svs/a010000/a015000/a015021/Ucayali_River_-_Hyperwall.mp4 river.mp4 &
get https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson land.json &
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx voice.onnx &
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin voices.bin &
wait
ls -lh *.mp4 *.onnx land.json voices.bin
for f in canopy.mp4 river.mp4; do
  ffprobe -v error -show_entries format=filename,duration -of csv "$f"
done
