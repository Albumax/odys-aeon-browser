"""On the tablet as root: read one decoded YouTube frame (second 13) out of the page. yt_frames.py URL AD=name [ENV=..] -> /tmp/yk/kare-name.png"""
import os, re, subprocess, sys
V = r'''import sys,gi,subprocess
gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(True);c.add_path_to_sandbox("/run/udev",True)
s=W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS,enable_smooth_scrolling=False,enable_webgl=False);s.set_media_playback_requires_user_gesture(False)
s.set_user_agent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1")
w=Gtk.Window();v=W.WebView(web_context=c,settings=s,website_policies=W.WebsitePolicies(autoplay=W.AutoplayPolicy.ALLOW));w.add(v);w.maximize();w.show_all();v.load_uri(sys.argv[1])
def js(t): v.evaluate_javascript(t,-1,None,None,None,lambda v,r:print(v.evaluate_javascript_finish(r).to_string(),flush=True))
Q="(()=>{let v=document.querySelector('video');if(!v)return 'yok';v.play();let r=v.getBoundingClientRect(),c=getComputedStyle(v);return JSON.stringify([v.videoWidth,v.videoHeight,r.x,r.y,r.width,r.height,c.objectFit,c.height,innerWidth,innerHeight,v.currentTime])})()"
import base64,os
def al(v,r):
    x=v.evaluate_javascript_finish(r).to_string()
    if x.startswith("data:"): open("/tmp/yk/kare-%s.png"%os.environ["AD"],"wb").write(base64.b64decode(x.split(",")[1]));print("yazildi",flush=True);Gtk.main_quit()
    else: print(x,flush=True)
P="(()=>{let v=document.querySelector('video');if(!v||!v.videoWidth)return 'bekliyor';if(!window.h){window.h=1;v.pause();v.currentTime=13;window.T=performance.now();return 'sarildi'}v.pause();if(v.seeking||performance.now()-T<4000)return 'araniyor '+v.currentTime;let c=document.createElement('canvas');c.width=640;c.height=360;c.getContext('2d').drawImage(v,0,0,640,360);return c.toDataURL('image/png')})()"
GLib.timeout_add(2000,lambda:v.evaluate_javascript(P,-1,None,None,None,al) or True)
Gtk.main()'''
os.makedirs("/tmp/yk", exist_ok=True); os.chown("/tmp/yk", 1000, 1000)
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12", GST_PLUGIN_FEATURE_RANK="vp9dec:0,avdec_vp9:0,vp9alphadecodebin:0,av1dec:0"); B.update(a.split("=", 1) for a in sys.argv[2:])
subprocess.run(["python3", "-c", V, sys.argv[1]], user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", timeout=60, stderr=open("/tmp/yk.log", "w"))
