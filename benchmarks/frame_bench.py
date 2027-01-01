"""On the tablet as root: how many frames of an animated page reach the screen? frame_bench.py [WxH|tam] [ENV=..]  (tam = maximized)
rAF = frames the page makes, ciz = draws of the browser window, ara = longest gap."""
import os, subprocess, sys, time
V = r'''import sys,time
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
a=sys.argv[1];w=Gtk.Window();v=W.WebView();v.get_settings().set_hardware_acceleration_policy(W.HardwareAccelerationPolicy.ALWAYS);w.add(v)
w.maximize() if a=="tam" else w.set_default_size(*map(int,a.split("x")));w.show_all()
v.load_html("""<body style='margin:0;background:#234;overflow:hidden'><div id=d style='width:320px;height:180px;background:#e84;will-change:transform'></div><script>let n=0,m=0,l=0,t0=performance.now();
function f(t){n++;if(l)m=Math.max(m,t-l);l=t;d.style.transform='translate('+(t/4%900)+'px,100px)';requestAnimationFrame(f)};requestAnimationFrame(f);function g(){let t=performance.now(),r=(n*1000/(t-t0)).toFixed(1)+' ara '+m.toFixed(0);n=m=0;t0=t;return r+' '+innerWidth+'x'+innerHeight}</script>""",None)
s={"n":0,"c":0,"t":time.monotonic(),"p":time.process_time()}
v.connect_after("draw",lambda *x:s.update(n=s["n"]+1) or False)
def q():
    t=time.monotonic();p=time.process_time();c=s["n"]/(t-s["t"]);u=(p-s["p"])/(t-s["t"])*100;s.update(n=0,t=t,p=p)
    v.evaluate_javascript("g()",-1,None,None,None,lambda v,r:print("   rAF %s ms | ciz %.1f/sn | pencere islemcisi %%%.0f"%(v.evaluate_javascript_finish(r).to_string(),c,u),flush=True));s["c"]+=1
    if s["c"]==3: GLib.timeout_add(300,Gtk.main_quit)
    return True
GLib.timeout_add(4000,q);Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", PATH="/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", LD_LIBRARY_PATH="/opt/aeon-webkit/lib")
B.update(a.split("=", 1) for a in sys.argv[2:]); print(*sys.argv[1:], flush=True)
subprocess.run(["python3", "-c", V, sys.argv[1]], stderr=open("/tmp/kare_olc.log", "w"), user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", timeout=30)
