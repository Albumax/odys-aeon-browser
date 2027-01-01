#!/bin/bash
# WSL: build (after configure.sh), test in emulation and pack the engine -> aeon-webkit.tgz
set -u; A=/root/aeon/webkit; O=/mnt/c/Tools/odys-aeon/linux/webkit; P=$A/paket; K=$A/yeni-jit; cd $A/derleme || exit 1
CCACHE_DIR=$A/ccache nice -n 10 ninja -j12 > ../hepsi.log 2>&1; r=$?; echo "derleme $r $(tail -1 ../hepsi.log | cut -c1-90)"; [ $r = 0 ] || { grep -E 'error|FAILED' ../hepsi.log | head; exit 1; }
grep -q "define WTF_PLATFORM_WAYLAND 1" cmakeconfig.h || { echo "HATA: Wayland destegi kapali"; exit 1; }
DESTDIR=$P cmake --install . > ../kur.log 2>&1 || { tail -3 ../kur.log; exit 1; }
cd $P/opt/aeon-webkit; for f in lib/lib*.so.*.*.* lib/webkit2gtk-4.1/WebKit*Process lib/webkit2gtk-4.1/injected-bundle/*.so lib/webkit2gtk-4.1/MiniBrowser; do [ -f $f ] && llvm-strip-19 --strip-unneeded $f; done
llvm-strip-19 -o $K/jsc $A/derleme/bin/jsc; cp lib/libjavascriptcoregtk-4.1.so.0.*.* $K/libjavascriptcoregtk-4.1.so.0
tar --exclude=./include --exclude='*.pc' -czf $O/aeon-webkit.tgz . ; ls -l $O/aeon-webkit.tgz | cut -c20-
bash $O/test.sh $K 2>/dev/null; timeout 100 python3 $O/random_test.py 45 | cut -c1-160 | head -8
