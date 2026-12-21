#!/bin/bash
set -eu
get() {
  curl --fail --silent --show-error --location --max-time 120 --retry 2 "$1" -o "$2"
}
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx voice.onnx &
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin voices.bin &
wait
ls -lh voice.onnx voices.bin
