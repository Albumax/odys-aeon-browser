"""On the tablet as root: YouTube as a real user sees it (no script running in the page). yt_timing.py URL [TAM=20] [SURE=70] [ENV=..]
Per 5 s: frames/s on the screen, longest gap, CPU % of the page thread, the compositor thread and the whole web process."""
import resource, collections, os, re, subprocess, sys, time
V = r'''import sys,os
try: os.setpriority(os.PRIO_PROCESS,0,-10)
except OSError: pass
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(True);c.add_path_to_sandbox("/run/udev",True)
s=W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS,enable_smooth_scrolling=False,enable_webgl=False);s.set_media_playback_requires_user_gesture(False)
s.set_user_agent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1")
w=Gtk.Window();v=W.WebView(web_context=c,settings=s,website_policies=W.WebsitePolicies(autoplay=W.AutoplayPolicy.ALLOW));w.add(v);w.maximize();w.show_all()
J="(()=>{let v=document.querySelector('video');if(!v)return 'yok';v.muted=false;v.volume=.25;if(v.paused)v.play();return 1})()"
GLib.timeout_add(9000,lambda:v.evaluate_javascript(J,-1,None,None,None,None) and False);GLib.timeout_add(14000,lambda:v.evaluate_javascript(J,-1,None,None,None,None) and False)
v.connect("web-process-terminated",lambda *a:print("  COKTU",flush=True));v.load_uri(sys.argv[1])
import os
if os.environ.get("TAM"): GLib.timeout_add(int(os.environ["TAM"])*1000,lambda:v.evaluate_javascript("document.querySelector('video').webkitEnterFullscreen()",-1,None,None,None,None) and False)
Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", WAYLAND_DEBUG="client",
         LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12", GST_PLUGIN_FEATURE_RANK="vp9dec:0,avdec_vp9:0,vp9alphadecodebin:0,av1dec:0,avdec_eac3:0,avdec_ac3:0,avdec_ac3_fixed:0,faad:300")
B.update(a.split("=", 1) for a in sys.argv[2:] if "=" in a); B = {k: v for k, v in B.items() if v}  # NAME= removes a variable
ON = B.pop("ONCELIK", "1") == "1"   # ONCELIK=0: without the priority limit
S = int(B.pop("SURE", 70)); log = open("/tmp/yt_zaman.log", "w")
resource.setrlimit(resource.RLIMIT_NICE, (30, 30) if ON else (0, 0))
p = subprocess.Popen(["python3", "-c", V, sys.argv[1]], stderr=log, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", start_new_session=True)
def th():
    r = collections.Counter()
    for q in os.listdir("/proc"):
        if not q.isdigit(): continue
        try:
            if open("/proc/%s/comm" % q).read().strip() != "WebKitWebProces": continue
            for t in os.listdir("/proc/%s/task" % q):
                n, f = re.match(r"\d+ \((.*)\) (.*)", open("/proc/%s/task/%s/stat" % (q, t)).read(), re.S).groups(); f = f.split(); u = int(f[11]) + int(f[12])
                r["hepsi"] += u; r["ana" if t == q else "cizim" if "ompositor" in n else "JIT" if "JIT" in n else "diger"] += u
        except (OSError, AttributeError): pass
    return r
o = []; a = th(); t = time.time()
while len(o) * 5 < S: time.sleep(max(0, t + 5 - time.time())); b = th(); n = time.time(); o.append((t, {k: (b[k] - a[k]) / (n - t) for k in b})); a, t = b, n
os.killpg(p.pid, 15); time.sleep(1); p.poll() is None and os.killpg(p.pid, 9)
s = collections.defaultdict(list)
for m in re.finditer(r"\[ *(?:(\d+):(\d+):)?([\d.]+)\].*?(wl_surface#\d+)\.attach\(wl_buffer", open("/tmp/yt_zaman.log", errors="replace").read()): s[m[4]].append(float(m[3]) / 1000)
x = max(s.values(), key=len, default=[]); off = None
E = x[-1] if x else 0; T = o[-1][0] + 5
for t, c in o:
    h = [y for y in x if t <= T - (E - y) < t + 5]; g = [w - q for q, w in zip(h, h[1:])] or [0]
    print("%3d sn %5.1f kare/sn, ara %4d ms |" % (t - o[0][0], len(h) / 5, max(g) * 1000), "  ".join("%s %3.0f" % (k, c.get(k, 0)) for k in ("ana", "cizim", "JIT", "diger", "hepsi")), flush=True)
