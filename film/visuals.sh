#!/bin/bash
set -eu
get() {
  curl --fail --silent --show-error --location --max-time 150 --retry 2 "$1" -o "$2"
}
get https://svs.gsfc.nasa.gov/vis/a000000/a004500/a004530/transect2014_720p30.mp4 canopy.mp4 &
if [ "$1" -le 8 ] && [ "$2" -gt 8 ]; then
  get https://assets.science.nasa.gov/content/dam/science/cds/svs/a010000/a015000/a015021/Ucayali_River_-_Hyperwall.mp4 river.mp4 &
fi
get https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson land.json &
wait
test -s canopy.mp4
test -s land.json
