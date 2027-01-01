#!/bin/bash
# WSL: configure WebKitGTK 2.54.5 (GTK 3) with JIT for the tablet. Source and libraries: /root/aeon/webkit
set -euo pipefail
W=/root/aeon/webkit; S=$W/sysroot; L=$S/usr/lib/arm-linux-gnueabihf
export PKG_CONFIG_LIBDIR=$L/pkgconfig:$S/usr/share/pkgconfig PKG_CONFIG_SYSROOT_DIR=$S CCACHE_DIR=$W/ccache; mkdir -p $W/derleme
# ninja shortens .../lib/gcc/../../include to sysroot/include; without this link it rebuilds everything every time
[ -e $S/include ] || ln -s usr/include $S/include
python3 /mnt/c/Tools/odys-aeon/linux/webkit/direct_scanout.py   # finished pages go straight to the screen
cmake -S $W/kaynak -B $W/derleme -G Ninja -DCMAKE_TOOLCHAIN_FILE=/mnt/c/Tools/odys-aeon/linux/webkit/toolchain.cmake -DPORT=GTK -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache -DCMAKE_C_FLAGS_RELEASE="-O2 -DNDEBUG -DG_DISABLE_CAST_CHECKS" -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG -DG_DISABLE_CAST_CHECKS" \
 -DCMAKE_INSTALL_PREFIX=/opt/aeon-webkit -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_LIBEXECDIR=lib -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON -DCMAKE_INSTALL_RPATH=/opt/aeon-webkit/lib \
 -DUSE_GTK4=OFF -DENABLE_JIT=ON -DENABLE_DFG_JIT=ON -DENABLE_C_LOOP=OFF -DENABLE_DOCUMENTATION=OFF -DENABLE_INTROSPECTION=OFF -DENABLE_WEBDRIVER=OFF -DENABLE_WEBGL=OFF -DUSE_LIBBACKTRACE=OFF -DUSE_SYSPROF_CAPTURE=OFF \
 -DENABLE_SPEECH_SYNTHESIS=OFF -DUSE_FLITE=OFF -DENABLE_GAMEPAD=OFF -DENABLE_BUBBLEWRAP_SANDBOX=ON -DENABLE_MINIBROWSER=ON -DBWRAP_EXECUTABLE=/usr/bin/bwrap -DDBUS_PROXY_EXECUTABLE=/usr/bin/xdg-dbus-proxy "$@"
grep -q "define WTF_PLATFORM_WAYLAND 1" $W/derleme/cmakeconfig.h || { echo "HATA: Wayland destegi kapali"; exit 1; }
