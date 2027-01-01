#!/bin/bash
# WSL: apply direct_scanout.py, build and write only the stripped main library -> /root/aeon/webkit/hizli/ (quick test; the full package: build.sh)
A=/root/aeon/webkit; S=$A/sysroot; L=$S/usr/lib/arm-linux-gnueabihf; python3 /mnt/c/Tools/odys-aeon/linux/webkit/direct_scanout.py || exit 1
export PKG_CONFIG_LIBDIR=$L/pkgconfig:$S/usr/share/pkgconfig PKG_CONFIG_SYSROOT_DIR=$S CCACHE_DIR=$A/ccache; cd $A/derleme
nice -n 10 ninja -j12 > ../dogrudan.log 2>&1; r=$?; grep -aE 'error: ' -A3 ../dogrudan.log | cut -c1-220 | head -30; tail -1 ../dogrudan.log | cut -c1-120; [ $r = 0 ] || exit 1
mkdir -p $A/hizli; f=$(readlink -f lib/libwebkit2gtk-4.1.so); llvm-strip-19 --strip-unneeded -o $A/hizli/$(basename $f) $f; llvm-readelf-19 -d $A/hizli/$(basename $f) | grep -iE 'runpath|rpath|wayland' ; gzip -1 -c $A/hizli/$(basename $f) > /mnt/c/Tools/odys-aeon/linux/webkit/libwebkit2gtk.gz; ls -l $A/hizli /mnt/c/Tools/odys-aeon/linux/webkit/libwebkit2gtk.gz
