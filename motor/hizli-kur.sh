#!/bin/bash
# Git Bash: hizli.sh, then put the library on the tablet (the version before dogrudan.py is /root/yedek/libwebkit2gtk-dogrudansiz.so)
cd /c/Tools/odys-aeon; export MSYS_NO_PATHCONV=1; wsl -d Debian -u root -- bash /mnt/c/Tools/odys-aeon/linux/webkit/hizli.sh || exit 1
bash araclar/g.sh "cd /opt/aeon-webkit/lib; gunzip > yeni.tmp && chmod 755 yeni.tmp && mv yeni.tmp libwebkit2gtk-4.1.so.0.24.8" 60 < linux/webkit/libwebkit2gtk.gz
