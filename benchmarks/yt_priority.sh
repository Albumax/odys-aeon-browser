#!/bin/bash
# On the tablet as root: yt_timing.py while the drawing/video threads of that test get a better priority. yt_priority.sh NICE JITNICE [yt_zaman args]
N=$1; J=$2; shift 2; cd /tmp/ol
( B=$(pgrep -f 'browser.py --bekle' | head -1)
for i in $(seq 38); do sleep 1
 for p in $(pgrep WebKitWebProces) $(pgrep -x python3); do
  { [ "$p" = "$B" ] || ! grep -q libwebkit2gtk /proc/$p/maps; } 2>/dev/null && continue
  for t in /proc/$p/task/*; do c=$(cat $t/comm 2>/dev/null); T=${t##*/}
   case "$c" in eadedCompositor|multiqueue*|appsrc*|*ReceiveQueue|v4l2*|python3|*videosink*|*vqueue*|*aqueue*) renice -n $N -p $T;; JITWorker|HeapHelper) renice -n $J -p $T;; esac
  done; done >/dev/null 2>&1; done ) &
python3 yt_timing.py 'https://m.youtube.com/watch?v=aqz-KE-bpKQ' SURE=40 "$@"; wait
