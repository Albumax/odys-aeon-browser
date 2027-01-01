#!/bin/bash
# WSL: runs every part of test.js in its own process with the unstripped build. section.sh [JSC_option=value ...]
A=/root/aeon/webkit; S=$A/sysroot; D=$A/derleme; mkdir -p $A/ara; cd $A/ara; E=""; for o in "$@"; do E="$E -E $o"; done
P=$(grep -oE '^  [a-z]+\(h\)' /mnt/c/Tools/odys-aeon/linux/webkit/test.js | tr -d ' ' | cut -d'(' -f1)
for p in $P; do (sed "s/^for (const n in T) {/for (const n of ['$p']) {/" /mnt/c/Tools/odys-aeon/linux/webkit/test.js > b-$p.js
 r=$(timeout 50 qemu-arm-static -cpu cortex-a9 -L $S -E LD_LIBRARY_PATH=$D/lib:$S/usr/lib/arm-linux-gnueabihf $E $D/bin/jsc b-$p.js 2>&1 | head -5; echo "c${PIPESTATUS[0]}")
 if [ "$(echo "$r" | head -1)" = "$(grep "^$p " $A/qk/s-debian)" ] && echo "$r" | tail -1 | grep -q 'c0$'; then echo "$p tamam"; else echo "$p SORUN: $(echo "$r" | tr '\n' ' ' | cut -c1-300)"; fi) & 
 while [ $(jobs -r | wc -l) -ge 12 ]; do sleep 0.2; done; done 2>/dev/null; wait
