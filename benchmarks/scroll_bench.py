"""On the tablet as root: swipe a page with a finger (uinput) while it loads and when it is quiet. scroll_bench.py URL [T1,T2=3,13] [ENV=..]
For each swipe block (3 swipes, 2.4 s): pictures handed to the screen per second, gaps over 50 ms, longest gap, CPU by thread (100 = one core)"""
import collections, fcntl, os, re, resource, struct, subprocess, sys, time
sys.argv[0] = "x"
f = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK); io = lambda n, v=0: fcntl.ioctl(f, n, v)
io(0x40045564, 1); io(0x40045564, 3); io(0x40045565, 0x14a); io(0x4004556e, 1)
for a in (0, 1, 0x2f, 0x35, 0x36, 0x39): io(0x40045567, a)
m = [0] * 64; m[0] = m[0x35] = 1279; m[1] = m[0x36] = 799; m[0x2f] = 1; m[0x39] = 65535
os.write(f, struct.pack("80sHHHHI", b"aeon-sinama", 3, 1, 1, 1, 0) + struct.pack("64i", *m) + bytes(4 * 64 * 3)); io(0x5501)
def e(*l):
    for t, c, v in l + ((0, 0, 0),): os.write(f, struct.pack("llHHi", 0, 0, t, c, v))
no = [0]; ZA = []
def swipe(y0=640, y1=180, s=.35):
    no[0] += 1; e((3, 0x2f, 0), (3, 0x39, no[0]), (3, 0x35, 640), (3, 0x36, y0), (1, 0x14a, 1), (3, 0, 640), (3, 1, y0)); t0 = time.time(); ZA.append(t0)
    while (k := (time.time() - t0) / s) < 1: y = int(y0 + (y1 - y0) * k); e((3, 0x36, y), (3, 1, y)); time.sleep(.012)
    e((3, 0x39, -1), (1, 0x14a, 0)); time.sleep(.45)
V = r'''import sys,os
try: os.setpriority(os.PRIO_PROCESS,0,-10)
except OSError: pass
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(True);c.add_path_to_sandbox("/run/udev",True)
s=W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS,enable_smooth_scrolling=False,enable_webgl=False,enable_back_forward_navigation_gestures=True)
s.set_user_agent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1")
w=Gtk.Window();v=W.WebView(web_context=c,settings=s);w.add(v);w.maximize();w.show_all()
st=W.UserContentFilterStore(path=os.path.expanduser("~/.cache/aeon-tarayici/engel"))
def bul(st,r):
    i=[x for x in st.fetch_identifiers_finish(r) if x.startswith("aeon-")];st.load(i[-1],None,lambda st,r:(v.get_user_content_manager().add_filter(st.load_finish(r)),v.load_uri(sys.argv[1])))
st.fetch_identifiers(None,bul)
v.connect("load-changed",lambda v,e:print(e.value_nick,flush=True))
def yer():
    v.evaluate_javascript("Math.round(scrollY)+'/'+document.documentElement.scrollHeight",-1,None,None,None,lambda o,r:print("yer",o.evaluate_javascript_finish(r).to_string(),flush=True));return True
GLib.timeout_add(4000,yer);Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", WAYLAND_DEBUG="client", LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12")
B.update(a.split("=", 1) for a in sys.argv[2:] if "=" in a); T = [float(x) for a in sys.argv[2:] if "=" not in a for x in a.split(",")] or [3, 13]
def cpu():
    r = {}
    for q in os.listdir("/proc"):
        if not q.isdigit(): continue
        try: n = open("/proc/%s/comm" % q).read().strip(); L = os.listdir("/proc/%s/task" % q)
        except OSError: continue
        for t in L:
            try: g, h = re.match(r"\d+ \((.*)\) (.*)", open("/proc/%s/task/%s/stat" % (q, t)).read(), re.S).groups()
            except (OSError, AttributeError): continue
            h = h.split(); r[t] = ("kworker" if n.startswith("kworker") else g if g != n else n, int(h[11]) + int(h[12]))
    return r
resource.setrlimit(resource.RLIMIT_NICE, (30, 30))
p = subprocess.Popen(["python3", "-c", V, sys.argv[1]], stdout=subprocess.PIPE, stderr=open("/tmp/kaydir.log", "w"), text=True, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", start_new_session=True)
for l in p.stdout:
    if "committed" in l: break
c0 = time.time(); R = []
for t in T:
    time.sleep(max(0, c0 + t - time.time())); a = cpu(); lt = time.localtime(); t0 = time.time(); [swipe() for _ in range(3)]; t1 = time.time(); b = cpu(); d = collections.Counter()
    for k, v in b.items(): d[v[0]] += v[1] - (a[k][1] if k in a else 0)
    R.append((t0, t1, {k: x / (t1 - t0) for k, x in d.items()}))
time.sleep(4.5); os.killpg(p.pid, 15); print(" ".join(l.strip() for l in p.stdout if "yer" in l or "fin" in l)); io(0x5502)
s = collections.defaultdict(list); M = 4294.967296   # libwayland prints the clock's lowest 32 bits of microseconds
for z in re.finditer(r"\[ *([\d.]+)\].*?(wl_surface#\d+)\.attach\(wl_buffer", open("/tmp/kaydir.log", errors="replace").read()): s[z[2]].append(float(z[1]) / 1000)
x = max(s.values(), key=len, default=[])
for (t0, t1, d), t in zip(R, T):
    y = [q for q in x if (q - t0 % M) % M <= t1 - t0]; g = [q - w for w, q in zip(y, y[1:])] or [9]
    zs = [(z - t0) for z in ZA if t0 - .01 <= z <= t1]; y2 = [(q - t0 % M) % M for q in y]
    yer = ['%d.%s%+d(%d)' % (max([i for i, z in enumerate(zs) if z <= w + .001] or [0]) + 1, '', (w - max([z for z in zs if z <= w + .001] or [0])) * 1000, (q - w) * 1000) for w, q in zip(y2, y2[1:]) if q - w > .05]
    print("%4.0f sn: %5.1f resim/sn, 50 ms ustu %d, en uzun %d ms | %s" % (t, len(y) / (t1 - t0), sum(q > .05 for q in g), max(g) * 1000, "  ".join("%s %.0f" % k for k in collections.Counter(d).most_common(4))), '| ara (hareket.ms(sure)):', ' '.join(yer))
