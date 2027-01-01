"""On the tablet as root: play a web video WITH sound in our browser engine and look for stutter. youtube_bench.py URL [LOAD_SECONDS] [ENV=..]  (TAM=25: fullscreen after 25 s)
Prints for 5 s blocks: resolution, frames shown, dropped, longest gap between two frames, gaps > 120 ms, stalls, seconds buffered; then the busiest threads.
The page counts only what its own script sees; "EKRAN" = frames really handed to the screen (needs the engine with direct_scanout.py), per 5 s."""
import collections, os, re, subprocess, sys, time
URL, LOAD = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 30
V = r'''import sys
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(True);c.add_path_to_sandbox("/run/udev",True)
s=W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS,enable_smooth_scrolling=False,enable_webgl=False);s.set_media_playback_requires_user_gesture(False)
s.set_user_agent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1")
w=Gtk.Window();v=W.WebView(web_context=c,settings=s,website_policies=W.WebsitePolicies(autoplay=W.AutoplayPolicy.ALLOW));w.add(v);w.maximize();w.show_all()
J="""(()=>{let v=document.querySelector('video');if(!v)return 'video yok: '+document.title;let k=window.__k;
if(!k||k.v!==v){k=window.__k={v:v,n:0,m:0,g:0,l:0,w:0,ct:v.currentTime,t:performance.now()};v.muted=false;v.volume=.25;v.addEventListener('waiting',()=>k.w++);
let f=(t)=>{k.n++;if(k.l){let d=t-k.l;if(d>k.m)k.m=d;if(d>120)k.g++}k.l=t;v.requestVideoFrameCallback(f)};v.requestVideoFrameCallback&&v.requestVideoFrameCallback(f)}
if(v.muted){v.muted=false;v.volume=.25}if(v.paused)v.play();let q=v.getVideoPlaybackQuality(),b=v.buffered.length?v.buffered.end(v.buffered.length-1)-v.currentTime:0,s=(performance.now()-k.t)/1000;
let r=v.videoWidth+'x'+v.videoHeight+' '+(k.n/s).toFixed(1)+' kare/sn, hiz '+((v.currentTime-k.ct)/s).toFixed(2)+', en uzun ara '+k.m.toFixed(0)+' ms, >120ms '+k.g+', bekleme '+k.w+', dusen '+q.droppedVideoFrames+'/'+q.totalVideoFrames+', tampon '+b.toFixed(0)+' sn'+(v.muted?' SESSIZ':'')+(v.error?' HATA '+v.error.message:'');
k.n=k.m=k.g=k.w=0;k.t=performance.now();k.ct=v.currentTime;return r})()"""
def q(): v.evaluate_javascript(J,-1,None,None,None,lambda v,r:print("  ",v.evaluate_javascript_finish(r).to_string(),flush=True));return True
v.connect("web-process-terminated",lambda *a:print("  COKTU",flush=True));v.load_uri(sys.argv[1]);GLib.timeout_add(5000,q)
import os
if os.environ.get("TAM"): GLib.timeout_add(int(os.environ["TAM"])*1000,lambda:v.evaluate_javascript("document.querySelector('video').webkitEnterFullscreen()",-1,None,None,None,None) and False)
Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", WAYLAND_DEBUG="client",
         LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12", GST_PLUGIN_FEATURE_RANK="vp9dec:0,avdec_vp9:0,vp9alphadecodebin:0,av1dec:0")
B.update(a.split("=", 1) for a in sys.argv[2:] if "=" in a); B = {k: v for k, v in B.items() if v}  # NAME= removes a variable
log = open("/tmp/youtube_olc.log", "w")
p = subprocess.Popen(["python3", "-c", V, URL], stderr=log, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", start_new_session=True); time.sleep(LOAD)
t = subprocess.run("top -H -b -d 12 -n 2 -w 150 | awk '/^top/{n++} n==2' | sed -n '3p;7,22p'; aeon-basamak durum | tail -1", shell=True, capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")).stdout
print(t, flush=True); time.sleep(3)
os.killpg(p.pid, 15); time.sleep(1); p.poll() is None and os.killpg(p.pid, 9)

s = collections.defaultdict(list)
for m in re.finditer(r"\[ *([\d.]+)\].*?(wl_surface#\d+)\.attach\(wl_buffer", open("/tmp/youtube_olc.log", errors="replace").read()): s[m[2]].append(float(m[1]) / 1000)
if s:
    a = max(s.values(), key=len); print("EKRAN", len(a), "kare"); i = a[0]
    while i < a[-1]:
        b = [x for x in a if i <= x < i + 5]; g = [y - x for x, y in zip(b, b[1:])]; i += 5
        if g: print("   %.1f kare/sn, en uzun ara %.0f ms, >120ms %d" % (len(b) / 5, max(g) * 1000, sum(x > .12 for x in g)))
