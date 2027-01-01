"""On the tablet as root: load a page, then follow its first result link, with the real browser's settings; where does the time go?
click_bench.py URL [LINK_JS] [ENV=..]   times in ms from the start of each load; CPU: 100 = one core"""
import collections, os, re, resource, subprocess, sys, time
V = r'''import sys,os,time,json
try: os.setpriority(os.PRIO_PROCESS,0,-10)
except OSError: pass
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,GLib,WebKit2 as W
c=W.WebContext.new_ephemeral();c.set_sandbox_enabled(True);c.add_path_to_sandbox("/run/udev",True)
s=W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS,enable_smooth_scrolling=False,enable_webgl=False)
s.set_user_agent(os.environ.get("UA") or "Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1")
w=Gtk.Window();v=W.WebView(web_context=c,settings=s);w.add(v);w.maximize();w.show_all()
T=[0,time.time()];n=[0]
def say(*a): print("%6d"%((time.time()-T[1])*1000),*a,flush=True)
Q="""(()=>{let t=performance.timing,n=t.navigationStart,p=performance.getEntriesByType('paint').map(e=>e.name[6]+e.name.slice(-5)+' '+Math.round(e.startTime)),r=performance.getEntriesByType('resource');
return JSON.stringify({yer:location.host+location.pathname.slice(0,30),baslik:document.title.slice(0,40),dns:t.domainLookupEnd-n,bagli:t.connectEnd-n,ilkbayt:t.responseStart-n,html:t.responseEnd-n,etkilesim:t.domInteractive-n,dcl:t.domContentLoadedEventEnd-n,yuk:t.loadEventEnd-n,boya:p,dosya:r.length,js:r.filter(e=>e.initiatorType=='script').length,dugum:document.querySelectorAll('*').length})})()"""
L=sys.argv[2] if len(sys.argv)>2 and sys.argv[2] else "(()=>{let a=[...document.querySelectorAll('a[href]')].filter(a=>{return a.innerText.length>12&&(!/google|youtube/.test(a.host)||/^.(url|goto)$/.test(a.pathname))})[0];if(!a)return 'yok '+[...document.querySelectorAll('a[href]')].filter(a=>a.innerText.length>12).slice(4,9).map(a=>a.href.slice(0,60)).join(' | ');let h=a.href;a.click();return h.slice(0,70)})()"
def ev(j,f): v.evaluate_javascript(j,-1,None,None,None,lambda o,r:f(o.evaluate_javascript_finish(r).to_string()))
def ch(v,e):
    say(e.value_nick)
    if e==W.LoadEvent.COMMITTED and n[0]<2: n[0]+=1;n[0]==KAC and basla()
KAC=int(os.environ.get("KAC","2"))   # the page that counts: 2 for Google, 1 for other sites
def basla():   # every 200 ms a question to the page; the delay of the answer is how long a tap would wait
    o=[];b=time.time()
    def sor():
        t=time.time()
        if t-b>10: bit(o,b);return False
        ev("1",lambda _:(o.append((t-b,time.time()-t)),GLib.timeout_add(200,sor)));return False
    sor()
def bit(o,b):
    say("BEKLEME saniye saniye en uzun (ms):"," ".join("%d"%max([int(d*1000) for t,d in o if int(t)==i] or [-1]) for i in range(11)))
    ev(Q,lambda t:(say("OLCUM",t),tik() if n[0]==KAC and not T[0] and not os.environ.get('TEK') else Gtk.main_quit()))
def tik():
    T[0]=1;n[0]=9
    GLib.timeout_add(9000,lambda:ev(Q,lambda t:(say('OLCUM',t),Gtk.main_quit())) and False)
    def go(h): say("tiklandi",h)
    T[1]=time.time();ev(L,go)
v.connect("load-changed",ch);v.connect("web-process-terminated",lambda *a:say("COKTU"));T[1]=time.time();
def git(*a): T[1]=time.time();v.load_uri(sys.argv[1])
st=W.UserContentFilterStore(path=os.path.expanduser("~/.cache/aeon-tarayici/engel"))   # the browser's own compiled block list
def bul(st,r):
    i=[x for x in st.fetch_identifiers_finish(r) if x.startswith("aeon-")]
    if not i or os.environ.get("ENGEL")=="0": say("engel yok");return git()
    st.load(i[-1],None,lambda st,r:(v.get_user_content_manager().add_filter(st.load_finish(r)),git()))
st.fetch_identifiers(None,bul);GLib.timeout_add(50000,Gtk.main_quit);Gtk.main()'''
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", LANG="tr_TR.UTF-8", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus", GDK_GL="gles",
         LD_LIBRARY_PATH="/opt/aeon-webkit/lib", WEBKIT_GST_DMABUF_FORMATS="NV12")
B.update(a.split("=", 1) for a in sys.argv[2:] if re.match(r"[A-Z_a-z0-9]+=", a)); B = {k: v for k, v in B.items() if v}
A = [a for a in sys.argv[2:] if not re.match(r"[A-Z_a-z0-9]+=", a)]
def cpu():
    r = {}
    for q in os.listdir("/proc"):
        if not q.isdigit(): continue
        try: n = open("/proc/%s/comm" % q).read().strip(); T = os.listdir("/proc/%s/task" % q)
        except OSError: continue
        for t in T:
            try: m, f = re.match(r"\d+ \((.*)\) (.*)", open("/proc/%s/task/%s/stat" % (q, t)).read(), re.S).groups()
            except (OSError, AttributeError): continue
            f = f.split(); r[t] = ("kworker" if n.startswith("kworker") else (n[:12] + ":" + m) if m != n else n, int(f[11]) + int(f[12]))
    return r
resource.setrlimit(resource.RLIMIT_NICE, (30, 30)); a = cpu(); t = time.time()
p = subprocess.Popen(["python3", "-c", V, sys.argv[1]] + A[:1], stdout=subprocess.PIPE, stderr=open("/tmp/tik.log", "w"), text=True, user=1000, group=1000, extra_groups=[44, 991, 995], env=B, cwd="/home/odys", start_new_session=True)
for l in p.stdout:
    print(l, end="", flush=True)
    if "tiklandi" in l or "finished" in l or "committed" in l:
        b = cpu(); n = time.time(); d = collections.Counter(); [d.update({v[0]: v[1] - a.get(k, v)[1] if k in a else v[1]}) for k, v in b.items()]; print("        islemci %.1f sn:" % (n - t), "  ".join("%s %.0f" % (k, x / (n - t)) for k, x in d.most_common(7) if x > 0)); a, t = b, n
