"""On the tablet as root: start time of a program, and what it waits for. startup_bench.py SECONDS PROGRAM ARGS...   Window = first picture change above the taskbar that lasts."""
import hashlib, os, subprocess, sys, time
E = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", DISPLAY=":0", HOME="/home/odys", LANG="tr_TR.UTF-8", XDG_CURRENT_DESKTOP="labwc:wlroots", XDG_SESSION_TYPE="wayland", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", PATH="/usr/local/bin:/usr/bin:/bin", MOZ_ENABLE_WAYLAND="1")
E.update(x.split("=", 1) for x in os.environ.get("EK", "").split()); K = dict(user=1000, group=1000, extra_groups=[44, 991, 995], env=E, cwd="/home/odys")
def pic(): return hashlib.md5(subprocess.run(["grim", "-g", "0,0 1280x700", "-s", "0.1", "-t", "ppm", "-"], stdout=subprocess.PIPE, **K).stdout).hexdigest()
def st(): v = list(map(int, open("/proc/stat").readline().split()[1:8])); d = next(l.split() for l in open("/proc/diskstats") if " mmcblk0 " in l); return v, int(d[5]) / 2048
a = pic(); s0 = st(); t = time.time(); p = subprocess.Popen(sys.argv[2:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, **K); seen = []
while time.time() - t < float(sys.argv[1]):
    time.sleep(0.4); b = pic()
    if b != a: seen.append("%.1f" % (time.time() - t)); a = b
    if len(seen) == 1 and s0: s1 = st(); d = [y - x for x, y in zip(s0[0], s1[0])]; n = sum(d); print("pencereye kadar: islemci %%%d, SD bekleme %%%d, bos %%%d, okunan %.0f MB" % (100 * (n - d[3] - d[4]) / n, 100 * d[4] / n, 100 * d[3] / n, s1[1] - s0[1])); s0 = None
print(os.path.basename(sys.argv[2]), "ekran degisimleri (s):", " ".join(seen[:9])); print(open("/proc/meminfo").read().split("\n")[2]); os.killpg(p.pid, 15); time.sleep(2)
