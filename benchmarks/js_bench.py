"""On the tablet as root: speed of JavaScript in the two engines, in a window of its own. js_bench.py [webkit|yeni|nojit|firefox ...]"""
import http.server, os, subprocess, sys, tempfile, threading, time, urllib.parse, shutil
H = b"""<!doctype html><meta charset=utf-8><div id=d></div><script>
function T(f){let t=performance.now();f();return (performance.now()-t).toFixed(0)}
function fib(n){return n<2?n:fib(n-1)+fib(n-2)}
onload=()=>setTimeout(()=>{let r={
hesap:T(()=>fib(27)), dizi:T(()=>{let a=[];for(let i=0;i<150000;i++)a.push({x:i*7%1000,y:''+i});a.sort((p,q)=>p.x-q.x);return a.map(e=>e.y.length).reduce((p,q)=>p+q)}),
metin:T(()=>{let s=JSON.stringify(Array.from({length:15000},(_,i)=>({id:i,ad:'k'+i})));JSON.parse(s);s.replace(/k(\\d)/g,'m$1')}),
sayfa:T(()=>{let d=document.getElementById('d');for(let i=0;i<1500;i++){let e=document.createElement('p');e.textContent='satir '+i;e.className='c'+i%9;d.appendChild(e)}d.offsetHeight})};
fetch('/s?'+Object.entries(r).map(e=>e.join('=')).join('&'))},1500)</script>"""
V = """import os,sys;os.environ["GDK_GL"]="gles"
import gi;gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,WebKit2 as W
w=Gtk.Window();v=W.WebView();w.add(v);w.maximize();w.show_all();v.load_uri(sys.argv[1]);Gtk.main()"""
got = []
class S(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        if s.path.startswith("/s?"): got.append(s.path[3:])
        s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(H if s.path == "/" else b"")
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8098), S).serve_forever, daemon=True).start()
B = dict(XDG_RUNTIME_DIR="/run/user/1000", WAYLAND_DISPLAY="wayland-0", HOME="/home/odys", PATH="/usr/local/bin:/usr/bin:/bin", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus")
U = "http://127.0.0.1:8098/"
for n in sys.argv[1:] or ["webkit", "nojit", "firefox"]:
    d = tempfile.mkdtemp(); os.chown(d, 1000, 1000); e = dict(B); a = ["firefox-esr", "--headless", "--no-remote", "--profile", d, U] if n == "firefox" else ["python3", "-c", V, U]
    if n == "yeni": e["LD_LIBRARY_PATH"] = "/opt/aeon-webkit/lib"
    if n == "nojit": e["JSC_useJIT"] = "0"
    got.clear(); p = subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, user=1000, group=1000, extra_groups=[44, 991, 995], env=e, cwd="/home/odys"); t = time.time()
    while not got and time.time() - t < 40: time.sleep(0.3)
    print(n, "ms:", got or "SONUC YOK", open("/run/aeon-hiz-durum").read(), flush=True)
    os.killpg(p.pid, 15); time.sleep(1.5); p.poll() is None and os.killpg(p.pid, 9); shutil.rmtree(d, ignore_errors=True)
