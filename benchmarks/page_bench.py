"""On the tablet as root: real sites in the installed or the trial engine. page_bench.py eski|yeni URL... -> seconds to 'finished', processor seconds after SURE (20) s, when the page came to rest, crashes"""
import os, subprocess, sys
V = r'''import os,sys,time,glob
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(False)
w=Gtk.Window();v=W.WebView.new_with_context(c);w.add(v);w.maximize();w.show_all()
s=v.get_settings();s.set_user_agent("Mozilla/5.0 (Linux; Android 14; Tablet) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36");s.set_enable_write_console_messages_to_stdout(False)
U=sys.argv[1:];S={}
def cpu():
    t=0
    for p in glob.glob("/proc/[0-9]*/stat"):
        try: a=open(p).read()
        except OSError: continue
        if "(WebKitWebProces" in a and int(open("/proc/%s/stat"%a.split()[0]).read().rsplit(")",1)[1].split()[1])==os.getpid(): f=a.rsplit(")",1)[1].split();t+=(int(f[11])+int(f[12]))/100
    return t
def ev(v,e):
    if e==W.LoadEvent.COMMITTED: S.setdefault("ilk",time.time()-S["t"])
    if e==W.LoadEvent.FINISHED: S.setdefault("bitti",time.time()-S["t"])
N=[0];T=int(os.environ.get("SURE","20"))
def tik(n):
    if n!=N[0]: return False
    S["y"].append(cpu());return True
def durul():    # last moment at which the page still used more than 40% of a core
    y=S["y"];b=[i for i in range(1,len(y)) if y[i]-y[i-1]>.2];return (b[-1]+1)/2 if b else 0
def say(n):    # when did the page reach so many elements
    if n!=N[0]: return False
    def g(v,r):
        try: k=int(v.evaluate_javascript_finish(r).to_string())
        except Exception: return
        for m in (300,800,1500):
            if k>=m and n==N[0]: S.setdefault("e%d"%m,"%.1f"%(time.time()-S["t"]))
    v.evaluate_javascript("document.getElementsByTagName('*').length",-1,None,None,None,g);return True
def olc(): v.evaluate_javascript("document.documentElement.scrollHeight+' '+document.getElementsByTagName('*').length",-1,None,None,None,lambda v,r:S.__setitem__("dom",v.evaluate_javascript_finish(r).to_string()));return False
def go():
    if not U: Gtk.main_quit();return False
    S.clear();S.update(t=time.time(),c=cpu(),u=U.pop(0));v.load_uri(S["u"]);N[0]+=1;S["y"]=[];GLib.timeout_add_seconds(T,end);GLib.timeout_add(T*1000-700,olc);GLib.timeout_add(500,tik,N[0]);GLib.timeout_add(700,say,N[0]);return False
def end(): print("  %-34s ilk %.1f s, bitti %s s, islemci %.1f s, durulma %.1f s, 300/800/1500 oge %s s, boy+oge %s"%(S["u"][8:42],S.get("ilk",-1),"%.1f"%S["bitti"] if "bitti" in S else "-",cpu()-S["c"],durul(),"/".join(S.get("e%d"%m,"-") for m in (300,800,1500)),S.get("dom")),flush=True);go();return False
v.connect("load-changed",ev);v.connect("web-process-terminated",lambda v,r:print("  COKTU",S.get("u"),r,flush=True));v.connect("load-failed",lambda v,e,u,g:print("  yuklenemedi",g.message,flush=True))
GLib.timeout_add(1500,go);Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles", SURE=os.environ.get("SURE", "20"))
if sys.argv[1] == "yeni": B["LD_LIBRARY_PATH"] = "/opt/aeon-webkit/lib"
print(sys.argv[1], flush=True)
subprocess.run(["python3", "-c", V] + sys.argv[2:], stderr=subprocess.DEVNULL, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", timeout=100)
print(open("/run/aeon-hiz-durum").read())
