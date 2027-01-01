#!/bin/bash
# WSL: runs test.js on an emulated Cortex-A9 in several modes; all answers must be equal. test.sh NEW_LIB_DIR
A=/root/aeon/webkit; S=$A/sysroot; L=${1:-$A/dene}; E=$A/eski/kok/usr/lib/arm-linux-gnueabihf; cd $A/qk; cp /mnt/c/Tools/odys-aeon/linux/webkit/{sina,hiz}.js .
k() { o=$1; l=$2; f=$3; shift 3; timeout 55 qemu-arm-static -cpu cortex-a9 -L $S -E LD_LIBRARY_PATH=$l:$S/usr/lib/arm-linux-gnueabihf $(printf -- "-E %s " "$@") ./js_kos $f > $o 2>&1; echo "cikis $?" >> $o; }
k s-debian $E test.js JSC_useJIT=0 & k s-yorum $L test.js JSC_useJIT=0 & k s-temel $L test.js JSC_useDFGJIT=0 & k s-tam $L test.js JSC_useJIT=1 &
k s-hizli $L test.js JSC_thresholdForJITAfterWarmUp=10 JSC_thresholdForJITSoon=10 JSC_thresholdForOptimizeAfterWarmUp=50 JSC_thresholdForOptimizeSoon=50 JSC_thresholdForOptimizeAfterLongWarmUp=50 JSC_useConcurrentJIT=0 & k s-copcu $L test.js JSC_slowPathAllocsBetweenGCs=300 & wait
for f in s-yorum s-temel s-tam s-hizli s-copcu; do echo "== $f: $(diff <(tail -n +2 s-debian) <(tail -n +2 $f) | grep -c '^[<>]') fark, $(wc -l < $f) satir, $(tail -1 $f)"; diff <(tail -n +2 s-debian) <(tail -n +2 $f) | head -8; done
