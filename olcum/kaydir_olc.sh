rm -rf /dev/shm/g; mkdir -p -m 777 /dev/shm/g; pgrep -l "squeekboard|xfce4-panel"
loginctl unlock-sessions; sleep 2; loginctl lock-sessions; sleep 3; python3 /root/kaydir.py >/dev/shm/k.log 2>&1 &
sleep 3.5; w sh -c "e=\$((\$(date +%s)+8)); while [ \$(date +%s) -lt \$e ]; do t=\$(date +%s.%N); grim -g '590,0 100x800' -t ppm /dev/shm/g/\$t.ppm; done"; wait; cp /dev/shm/k.log /dev/shm/g/
