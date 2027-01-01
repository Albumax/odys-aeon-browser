"""On the tablet as root: play a file (or the video of a web address) in a web page. video_bench.py eski|yeni kum|kumsuz FILE [ENV=..] -> frames, dropped frames, processor, is the hardware decoder open?  (kumsuz = without the browser's sandbox)"""
import glob, http.server, os, re, subprocess, sys, threading, time
F = sys.argv[3]   # BEKLE=seconds before the processor is measured (web address: about 38)
class S(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        if s.path != "/v.mp4": b = b"<!doctype html><title>v</title><body style='margin:0;background:#000'><video id=v src=/v.mp4 autoplay muted loop style='width:100%;height:100vh'></video>"; s.send_response(200); s.send_header("Content-Type", "text/html"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b); return
        n = os.path.getsize(F); m = re.match(r"bytes=(\d+)-(\d*)", s.headers.get("Range", "")); a = int(m[1]) if m else 0; e = int(m[2]) if m and m[2] else n - 1
        s.send_response(206 if m else 200); s.send_header("Content-Type", "video/mp4"); s.send_header("Accept-Ranges", "bytes"); s.send_header("Content-Length", str(e - a + 1)); m and s.send_header("Content-Range", "bytes %d-%d/%d" % (a, e, n)); s.end_headers()
        with open(F, "rb") as f:
            f.seek(a)
            try: s.wfile.write(f.read(e - a + 1))
            except OSError: pass
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8097), S).serve_forever, daemon=True).start()
V = r'''import sys
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(sys.argv[1]=="kum")
if sys.argv[1]=="kum": c.add_path_to_sandbox("/run/udev",True)
w=Gtk.Window();v=W.WebView.new_with_context(c);w.add(v);w.maximize();w.show_all()
v.get_settings().set_media_playback_requires_user_gesture(False);v.get_settings().set_hardware_acceleration_policy(W.HardwareAccelerationPolicy.ALWAYS)
def q(): v.evaluate_javascript("(()=>{let v=document.querySelector('video');if(!v)return 'video yok '+document.title;if(v.paused){v.muted=true;v.play()}let q=v.getVideoPlaybackQuality();return [v.videoWidth+'x'+v.videoHeight,'zaman',v.currentTime.toFixed(1),'kare',q.totalVideoFrames,'dusen',q.droppedVideoFrames,v.error?'HATA '+v.error.message:''].join(' ')})()",-1,None,None,None,lambda v,r:print("  ",v.evaluate_javascript_finish(r).to_string(),flush=True));return True
v.connect("web-process-terminated",lambda v,r:print("  COKTU",flush=True))
v.get_settings().set_user_agent(sys.argv[2][:4]=="http" and "Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1" or None);v.load_uri(sys.argv[2] if sys.argv[2][:4]=="http" else "http://127.0.0.1:8097/");GLib.timeout_add(5000,q);Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles")
if sys.argv[1] == "yeni": B.update(LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12", GST_PLUGIN_FEATURE_RANK="vp9dec:0,avdec_vp9:0,vp9alphadecodebin:0,av1dec:0")
B.update(a.split("=", 1) for a in sys.argv[4:])
print(*sys.argv[1:], flush=True); log = open("/tmp/video_olc.log", "w")
p = subprocess.Popen(["python3", "-c", V, sys.argv[2], F], stderr=log, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", start_new_session=True)
c = lambda: list(map(int, open("/proc/stat").readline().split()[1:8])); time.sleep(int(os.environ.get("BEKLE", 6))); x = c(); time.sleep(9.5); d = [b - a for a, b in zip(x, c())]
hw = False
for f in glob.glob("/proc/[0-9]*/fd/*"):
    try: hw |= os.readlink(f) == "/dev/video1"
    except OSError: pass
print("   islemci %%%d, donanim cozucu %s, %s" % (100 - 100 * (d[3] + d[4]) / sum(d), "ACIK" if hw else "kapali", open("/run/aeon-hiz-durum").read()), flush=True)
os.killpg(p.pid, 15); time.sleep(1.5); p.poll() is None and os.killpg(p.pid, 9)
