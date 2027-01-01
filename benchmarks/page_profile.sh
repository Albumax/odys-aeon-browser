#!/bin/bash
# On the tablet as root: profile the page thread for SEC seconds from the moment page URL arrives. page_profile.sh URL [SEC] [ENV=..] -> /tmp/g.txt, /tmp/g.taban
U=$1; N=${2:-5}; shift 2; export LC_ALL=C; cd /tmp/ol; (timeout $((N+12)) python3 click_bench.py "$U" TEK=1 KAC=1 "$@" >/tmp/tik.txt 2>&1 &)
for i in $(seq 100); do sleep .1; grep -q started /tmp/tik.txt && break; done
P=$(pgrep -n WebKitWebProces); (sleep 2; awk '/libwebkit2gtk-4.1.so/&&!w{split($1,a,"-");w=a[1]} /libjavascriptcoregtk/&&!j{split($1,a,"-");j=a[1]} END{print w,j}' /proc/$P/maps > /tmp/g.taban) &
perf record -q -o /tmp/g.data -F 500 -t $P -- sleep $N >/dev/null 2>&1
perf report -i /tmp/g.data --sort dso 2>/dev/null | grep -v '^#' | grep . | head -9; perf script -i /tmp/g.data -F time,ip,dso 2>/dev/null > /tmp/g.txt; sleep 3; cat /tmp/g.taban
