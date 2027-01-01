"""On the tablet as root: open a site for some seconds, take pictures, add up the processor time. site_bench.py NAME SECONDS PROGRAM ARGS..."""
import os, subprocess, sys, time
E = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", DISPLAY=":0", HOME="/home/odys", LANG="tr_TR.UTF-8", XDG_CURRENT_DESKTOP="labwc:wlroots", XDG_SESSION_TYPE="wayland", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", PATH="/usr/local/bin:/usr/bin:/bin", MOZ_ENABLE_WAYLAND="1", GDK_GL="gles")
K = dict(user=1000, group=1000, extra_groups=[44, 991, 995], env=E, cwd="/home/odys"); n, sec = sys.argv[1], int(sys.argv[2])
c = lambda: list(map(int, open("/proc/stat").readline().split()[1:8]))
p = subprocess.Popen(sys.argv[3:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, **K); t = time.time(); use = []
for i in range(1, 4):
    a = c(); time.sleep(max(0, t + sec * i / 3 - time.time())); d = [y - x for x, y in zip(a, c())]; use.append("%%%d" % (100 - 100 * (d[3] + d[4]) / sum(d)))
    subprocess.run(["grim", "-s", "0.3", "/dev/shm/%s%d.png" % (n, i)], **K)
print(n, "islemci (uc dilim):", *use, open("/run/aeon-hiz-durum").read(), open("/proc/meminfo").read().split("\n")[2], flush=True)
os.killpg(p.pid, 15); time.sleep(2); p.poll() is None and os.killpg(p.pid, 9)
