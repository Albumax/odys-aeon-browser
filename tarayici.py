#!/usr/bin/python3
"""Light web browser for the tablet. WebKit under GTK 3 can draw with the Mali-400 (OpenGL ES 2); GTK 4 browsers and Firefox need ES 3 and draw everything with the CPU (measured: 17 against 2 pictures per second)."""
import hashlib, html, json, os, re, subprocess, sys, time, urllib.parse
try: os.setpriority(os.PRIO_PROCESS, 0, -10)   # this window hands every picture to the screen; page code runs in another process at 0
except OSError: pass   # LimitNICE= in aeon-labwc.service is missing
os.environ["GDK_GL"] = "gles"
import gi
for n, v in (("Gtk", "3.0"), ("Gdk", "3.0"), ("WebKit2", "4.1")): gi.require_version(n, v)
from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2 as W
W.get_major_version(); os.environ.pop("LD_LIBRARY_PATH", None)   # the engine is loaded; programs opened from here must use Debian's libraries
DATA, CACHE = GLib.get_user_data_dir() + "/aeon-tarayici", GLib.get_user_cache_dir() + "/aeon-tarayici"
for d in (DATA, CACHE): os.makedirs(d, mode=0o700, exist_ok=True)
CSS = b""".arac { background: #232633; padding: 4px 6px; } .arac button { min-width: 42px; min-height: 42px; padding: 0 6px; border: none; background: transparent; box-shadow: none; color: #e8eaf0; }
.arac button:active { background: #5294e2; } .arac button:disabled { opacity: .35; } .arac entry { min-height: 40px; font-size: 16px; } notebook header { background: #1c1f2a; } notebook tab { padding: 6px 8px; min-height: 30px; }
notebook tab button { min-width: 30px; min-height: 30px; padding: 0; border: none; background: transparent; box-shadow: none; } .bilgi { background: #2a2d3a; padding: 6px 12px; } progressbar trough, progressbar progress { min-height: 3px; } """
# advertising and tracking servers: not loaded at all, which is also the biggest saving on this processor
AD = """doubleclick.net googlesyndication.com googletagservices.com googletagmanager.com google-analytics.com adservice.google.com googleadservices.com 2mdn.net adnxs.com adsrvr.org adform.net criteo.com criteo.net taboola.com outbrain.com
rubiconproject.com pubmatic.com openx.net casalemedia.com smartadserver.com amazon-adsystem.com moatads.com scorecardresearch.com quantserve.com hotjar.com chartbeat.com teads.tv yieldmo.com sharethrough.com indexww.com gemius.pl
gemius.com.tr admatic.com.tr reklamstore.com adhood.com virgul.com seedtag.com onesignal.com pushwoosh.com mgid.com revcontent.com zedo.com media.net bidswitch.net 3lift.com lijit.com sovrn.com contextweb.com turn.com mathtag.com bluekai.com
demdex.net krxd.net everesttech.net agkn.com rlcdn.com tapad.com segment.io segment.com mixpanel.com fullstory.com mouseflow.com clarity.ms newrelic.com nr-data.net bat.bing.com mc.yandex.ru an.yandex.ru adfox.ru ads-twitter.com analytics.tiktok.com
connect.facebook.net ads.linkedin.com px.ads.linkedin.com permutive.com id5-sync.com primis.tech connatix.com adroll.com yieldlove.com gumgum.com kargo.com undertone.com adkernel.com dable.io insider.com useinsider.com""".split()
def cls(w, *c):
    for k in c: w.get_style_context().add_class(k)
    return w
def load(n, d):
    try: return json.load(open(DATA + "/" + n))
    except (OSError, ValueError): return d
def save(n, v):
    with open(DATA + "/" + n + ".yeni", "w") as f: json.dump(v, f, ensure_ascii=False)
    os.replace(DATA + "/" + n + ".yeni", DATA + "/" + n)
def address(t):
    t = t.strip()
    if re.match(r"^(https?|file|about|webkit):", t, re.I): return t
    if " " not in t and (re.match(r"^[^/\s:]+\.[^/\s.]{2,}(:\d+)?(/.*)?$", t) or re.match(r"^(localhost|\d+\.\d+\.\d+\.\d+)(:\d+)?(/.*)?$", t)): return ("http://" if re.match(r"^(localhost|\d+\.)", t) else "https://") + t
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(t)

class Win(Gtk.ApplicationWindow):
    def __init__(s, app):
        super().__init__(application=app, title="İnternet", icon_name="web-browser"); s.set_default_size(1100, 680); s.maximize(); s.marks = load("yer-imleri.json", []); s.hist = load("gecmis.json", []); s.hist_wait = 0; s.opt = load("ayar.json", {"engel": True, "mobil": True, "yakin": 1.0}); s.filter = None; s.closed = []; s.shown = ""
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); s.add(v); s.bar = cls(Gtk.Box(spacing=2), "arac"); v.pack_start(s.bar, False, False, 0)
        s.back = s.btn("go-previous-symbolic", lambda: s.w().go_back()); s.fwd = s.btn("go-next-symbolic", lambda: s.w().go_forward()); s.rel = s.btn("view-refresh-symbolic", lambda: s.w().stop_loading() if s.w().is_loading() else s.w().reload()); s.btn("go-home-symbolic", lambda: s.home(s.w()))
        s.url = Gtk.Entry(placeholder_text="Adres yaz ya da ara", input_purpose=Gtk.InputPurpose.URL); s.url.connect("activate", lambda e: (s.w().load_uri(address(e.get_text())), s.w().grab_focus()) if e.get_text().strip() else None); s.url.connect("focus-in-event", lambda e, _: GLib.idle_add(lambda: e.select_region(0, -1))); s.bar.pack_start(s.url, True, True, 4)
        s.star = s.btn("non-starred-symbolic", s.mark); s.btn("tab-new-symbolic", lambda: s.tab(True)); s.menu = Gtk.MenuButton(); s.menu.add(Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.LARGE_TOOLBAR)); s.bar.pack_start(s.menu, False, False, 0); s.popover()
        s.prog = Gtk.ProgressBar(); v.pack_start(s.prog, False, False, 0); s.info = cls(Gtk.Box(spacing=10), "bilgi"); s.info.set_no_show_all(True); v.pack_start(s.info, False, False, 0)
        s.nb = Gtk.Notebook(scrollable=True, show_border=False, show_tabs=False); s.nb.connect("switch-page", lambda n, w, i: GLib.idle_add(s.sync)); v.pack_start(s.nb, True, True, 0); s.connect("key-press-event", s.key)
        s.data = W.WebsiteDataManager(base_data_directory=DATA, base_cache_directory=CACHE); s.data.set_itp_enabled(True); s.ctx = W.WebContext(website_data_manager=s.data); s.ctx.set_sandbox_enabled(True); os.path.isdir("/run/udev") and s.ctx.add_path_to_sandbox("/run/udev", True); s.ctx.set_cache_model(W.CacheModel.DOCUMENT_BROWSER); s.ctx.set_preferred_languages(["tr-TR", "tr", "en"])
        s.data.get_cookie_manager().set_persistent_storage(DATA + "/cerezler.sqlite", W.CookiePersistentStorage.SQLITE); s.ctx.connect("download-started", s.download); s.users = W.UserContentManager()
        s.set = W.Settings(hardware_acceleration_policy=W.HardwareAccelerationPolicy.ALWAYS, enable_smooth_scrolling=False, enable_back_forward_navigation_gestures=True, enable_webgl=False, enable_developer_extras=False, enable_page_cache=True, javascript_can_open_windows_automatically=False, default_font_family="Noto Sans", sans_serif_font_family="Noto Sans"); s.agent()
        rules = [{"trigger": {"url-filter": "^[a-z]+://([^/:]*\\.)?%s[/:]" % re.escape(d), "load-type": ["third-party"]}, "action": {"type": "block"}} for d in AD] + [{"trigger": {"url-filter": u}, "action": {"type": "block"}} for u in [r"^https://[^/]*youtube\.com/" + k for k in ("youtubei/v1/log_event", "api/stats/ads", "api/stats/qoe", "pagead/", "ptracking")] + [r"^https://play\.google\.com/log"]]
        raw = json.dumps(rules).encode(); s.fid = "aeon-" + hashlib.md5(raw).hexdigest()[:8]; st = W.UserContentFilterStore(path=CACHE + "/engel")   # compiled once, later only read; a '|' in one rule makes WebKit refuse the whole list
        def found(st, r):
            try: s.filter_use(st.load_finish(r))
            except GLib.Error: st.save(s.fid, GLib.Bytes.new(raw), None, s.filter_ready)
        st.load(s.fid, None, found)
        v.show_all(); s.connect("delete-event", s.leave)
    def btn(s, ic, fn): b = Gtk.Button(); b.add(Gtk.Image.new_from_icon_name(ic, Gtk.IconSize.LARGE_TOOLBAR)); b.set_focus_on_click(False); b.connect("clicked", lambda *a: fn()); s.bar.pack_start(b, False, False, 0); return b
    def w(s): return s.nb.get_nth_page(s.nb.get_current_page())
    def filter_ready(s, st, r):
        try: s.filter_use(st.save_finish(r))
        except GLib.Error as e: print("engelleme listesi:", e.message)
    def filter_use(s, f): s.filter = f; s.opt["engel"] and s.users.add_filter(f)
    # Mobile pages carry far fewer scripts (YouTube: list after 16 s, desktop page still empty after 27 s).
    def agent(s): s.set.set_user_agent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1" if s.opt["mobil"] else None)
    # -- tabs
    def tab(s, focus=False, rel=None, uri=None, front=True):
        w = W.WebView(related_view=rel, user_content_manager=s.users, settings=s.set) if rel else W.WebView(web_context=s.ctx, user_content_manager=s.users, settings=s.set, website_policies=W.WebsitePolicies(autoplay=W.AutoplayPolicy.DENY))
        w.set_zoom_level(s.opt["yakin"]); w.set_background_color(Gdk.RGBA(1, 1, 1, 1)); h = Gtk.Box(spacing=4); t = Gtk.Label(label="Yeni sekme", ellipsize=3, width_chars=16, max_width_chars=16, xalign=0); x = Gtk.Button(); x.add(Gtk.Image.new_from_icon_name("window-close-symbolic", Gtk.IconSize.MENU)); x.connect("clicked", lambda *a: s.close(w)); h.pack_start(t, True, True, 0); h.pack_start(x, False, False, 0); h.show_all()
        w.connect("notify::title", lambda *a: (t.set_text(w.get_title() or w.get_uri() or "Yeni sekme"), s.visit(w), s.sync()))
        w.connect("load-changed", lambda _, e: e == W.LoadEvent.FINISHED and s.visit(w))
        for p in ("uri", "estimated-load-progress", "is-loading"): w.connect("notify::" + p, lambda *a: s.sync())
        w.connect("notify::has-tooltip", lambda *a: w.get_has_tooltip() and w.set_has_tooltip(False))   # after a touch the title stayed in the middle of a fullscreen video
        w.connect("create", lambda _, a: s.tab(rel=w)); w.connect("close", s.close); w.connect("decide-policy", s.policy); w.connect("web-process-terminated", lambda _, why: s.say("Sayfa kapandı" + (" (bellek yetmedi)" if why == W.WebProcessTerminationReason.EXCEEDED_MEMORY_LIMIT else "") + ".", "Yeniden aç", w.reload))
        w.connect("enter-fullscreen", lambda *a: (s.bar.hide(), s.nb.set_show_tabs(False)) and False); w.connect("leave-fullscreen", lambda *a: (s.bar.show(), s.nb.set_show_tabs(s.nb.get_n_pages() > 1)) and False)
        w.show(); i = s.nb.append_page(w, h); s.nb.set_tab_reorderable(w, True); s.nb.set_show_tabs(s.nb.get_n_pages() > 1); front and s.nb.set_current_page(i)
        if uri: w.load_uri(uri)
        elif not rel: s.home(w)
        if focus: s.url.set_text(""); s.url.grab_focus()
        elif front: w.grab_focus()
        return w
    def close(s, w):
        if w.get_uri() and w.get_uri().startswith("http"): s.closed = (s.closed + [w.get_uri()])[-10:]
        s.nb.remove_page(s.nb.page_num(w)); w.destroy(); n = s.nb.get_n_pages(); s.nb.set_show_tabs(n > 1)
        if not n: s.hide()   # stays ready in memory: the next start is immediate
    def leave(s, *a):
        s.hide(); [s.close(w) for w in s.nb.get_children()]; return True
    def policy(s, w, d, kind):
        if kind == W.PolicyDecisionType.RESPONSE and not d.is_mime_type_supported(): d.download(); return True
        if kind == W.PolicyDecisionType.NAVIGATION_ACTION:
            a = d.get_navigation_action(); u = a.get_request().get_uri()
            if a.get_mouse_button() == 2 and u.startswith("http"): d.ignore(); s.tab(uri=u, front=False); return True
        return False
    def sync(s):
        w = s.w()
        if not w: return
        u = w.get_uri() or ""; u = "" if u.startswith("about:") else u; s.back.set_sensitive(w.can_go_back()); s.fwd.set_sensitive(w.can_go_forward()); p = w.get_estimated_load_progress(); s.prog.set_fraction(p if w.is_loading() else 0)
        s.rel.get_child().set_from_icon_name("process-stop-symbolic" if w.is_loading() else "view-refresh-symbolic", Gtk.IconSize.LARGE_TOOLBAR); s.star.get_child().set_from_icon_name("starred-symbolic" if any(m[1] == u for m in s.marks) else "non-starred-symbolic", Gtk.IconSize.LARGE_TOOLBAR); s.star.set_sensitive(bool(u))
        if u != s.shown or not s.url.has_focus(): s.shown = u; s.url.set_text(u)   # while typing only a new address replaces the text
        s.set_title((w.get_title() or "İnternet") if u else "İnternet")
    def home(s, w):
        k = "".join("<a href='%s'><b>%s</b>%s</a>" % (html.escape(u, True), html.escape((urllib.parse.urlsplit(u).hostname or "?").removeprefix("www.")[:1].upper()), html.escape(t[:26])) for t, u in s.marks)
        w.load_html("""<!doctype html><meta charset=utf-8><title>Yeni sekme</title><style>body{background:#1c1f2a;color:#e8eaf0;font:16px Noto Sans;margin:60px auto;max-width:980px;text-align:center}a{display:inline-block;width:150px;margin:10px;padding:18px 8px;background:#2a2d3a;border-radius:12px;color:#e8eaf0;text-decoration:none;vertical-align:top}
b{display:block;font-size:30px;margin-bottom:8px;color:#5294e2}p{color:#8d94a6}</style><h2>Yer imleri</h2>""" + (k or "<p>Henüz yok. Bir sitedeyken yukarıdaki yıldıza dokun, burada görünür.</p>"), "about:blank")
    # -- history: [time, title, address], newest first, one line per address, at most 1000
    def visit(s, w):
        u = w.get_uri() or ""
        if not u.startswith("http"): return
        s.hist = [[int(time.time()), (w.get_title() or u)[:200], u]] + [h for h in s.hist if h[2] != u][:999]
        if not s.hist_wait: s.hist_wait = GLib.timeout_add_seconds(3, s.hist_save)   # pages change their title often; write once
    def hist_save(s): s.hist_wait = 0; save("gecmis.json", s.hist); return False
    def hist_clear(s): s.hist = []; s.hist_wait and GLib.source_remove(s.hist_wait); s.hist_save()
    def history(s):
        w = s.w(); w = w if w and not (w.get_uri() or "").startswith("http") else s.tab(); k = []; day = None
        for t, n, u in s.hist:
            l = time.localtime(t); d = time.strftime("%d.%m.%Y", l); d = {time.strftime("%d.%m.%Y"): "Bugün", time.strftime("%d.%m.%Y", time.localtime(time.time() - 86400)): "Dün"}.get(d, d)
            if d != day: day = d; k.append("<h3>%s</h3>" % d)
            k.append("<a href='%s'><i>%s</i><b>%s</b><small>%s</small></a>" % (html.escape(u, True), time.strftime("%H:%M", l), html.escape(n), html.escape((urllib.parse.urlsplit(u).hostname or "").removeprefix("www."))))
        w.load_html("""<!doctype html><meta charset=utf-8><title>Geçmiş</title><style>body{background:#1c1f2a;color:#e8eaf0;font:16px Noto Sans;margin:24px auto;max-width:980px;padding:0 16px}input{width:100%;box-sizing:border-box;height:46px;font-size:17px;padding:0 14px;border:0;border-radius:10px;background:#2a2d3a;color:#e8eaf0}
h3{color:#8d94a6;margin:22px 0 6px}a{display:flex;gap:14px;align-items:center;min-height:46px;border-bottom:1px solid #2a2d3a;color:#e8eaf0;text-decoration:none}i,small{font-style:normal;color:#8d94a6;flex:none}b{flex:1;font-weight:400;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.ara h3,.yok{display:none}</style><h2>Geçmiş</h2>""" + ("<input placeholder='Geçmişte ara'>" + "".join(k) + """<script>const L=[...document.querySelectorAll('a')].map(a=>[a,(a.textContent+a.href).toLocaleLowerCase('tr')]);document.querySelector('input').oninput=e=>{const q=e.target.value.trim().toLocaleLowerCase('tr');document.body.className=q?'ara':'';for(const[a,t]of L)a.className=t.includes(q)?'':'yok'}</script>""" if k else "<p>Henüz yok. Gezdiğin sayfalar burada görünür."), "about:blank")
    def mark(s):
        w = s.w(); u = w.get_uri(); n = [m for m in s.marks if m[1] != u]; s.marks = n if len(n) < len(s.marks) else n + [[w.get_title() or u, u]]; save("yer-imleri.json", s.marks); s.sync()
    # -- menu and messages
    def popover(s):
        p = Gtk.Popover(); b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=12); p.add(b); s.menu.set_popover(p); z = Gtk.Box(spacing=6); b.pack_start(z, False, False, 0); lab = Gtk.Label(label="%%%d" % (s.opt["yakin"] * 100))
        def zoom(d):
            s.opt["yakin"] = min(2.5, max(0.5, round(s.opt["yakin"] + d, 1))); lab.set_text("%%%d" % (s.opt["yakin"] * 100)); save("ayar.json", s.opt); [x.set_zoom_level(s.opt["yakin"]) for x in s.nb.get_children()]
        z.pack_start(Gtk.Label(label="Büyüklük"), True, True, 0); [z.pack_start(x, False, False, 0) for x in (s.small("−", lambda: zoom(-.1)), lab, s.small("+", lambda: zoom(.1)))]
        def sw(text, k, fn):
            h = Gtk.Box(spacing=20); h.pack_start(Gtk.Label(label=text, xalign=0), True, True, 0); w = Gtk.Switch(active=s.opt[k]); w.connect("notify::active", lambda w, _: (s.opt.__setitem__(k, w.get_active()), save("ayar.json", s.opt), fn(), s.w().reload())); h.pack_start(w, False, False, 0); b.pack_start(h, False, False, 4)
        sw("Reklam ve izleyicileri engelle", "engel", lambda: s.filter and (s.users.add_filter(s.filter) if s.opt["engel"] else s.users.remove_all_filters())); sw("Sitelerin mobil hâlini iste (daha hafif)", "mobil", s.agent)
        for t, f in (("Geçmiş", s.history), ("Kapatılan sekmeyi aç", lambda: s.closed and s.tab(uri=s.closed.pop())), ("Bu sayfayı Firefox'ta aç", lambda: subprocess.Popen(["firefox-esr", s.w().get_uri()], preexec_fn=lambda: os.setpriority(os.PRIO_PROCESS, 0, 0), start_new_session=True)), ("İndirilenler", lambda: subprocess.Popen(["thunar", s.dl()], start_new_session=True)), ("Yalnız geçmişi sil", lambda: (s.hist_clear(), s.say("Geçmiş silindi."))), ("Çerezleri ve geçmişi sil", lambda: s.hist_clear() or s.data.clear(W.WebsiteDataTypes.ALL, 0, None, lambda d, r: s.say("Silindi.")))):
            x = Gtk.Button(label=t, relief=Gtk.ReliefStyle.NONE); x.set_size_request(-1, 42); x.get_child().set_xalign(0); x.connect("clicked", lambda _, f=f: (p.popdown(), f())); b.pack_start(x, False, False, 0)
        b.show_all()
    def small(s, t, fn): b = Gtk.Button(label=t); b.set_size_request(46, 42); b.connect("clicked", lambda *a: fn()); return b
    def say(s, text, act=None, fn=None):
        [c.destroy() for c in s.info.get_children()]; s.info.pack_start(Gtk.Label(label=text, ellipsize=3, xalign=0), True, True, 0)
        if act: s.info.pack_start(s.small(act, lambda: (s.info.hide(), fn())), False, False, 0)
        s.info.pack_start(s.small("Kapat", s.info.hide), False, False, 0); [c.show_all() for c in s.info.get_children()]; s.info.show()
    def dl(s): d = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or GLib.get_home_dir() + "/İndirilenler"; os.makedirs(d, exist_ok=True); return d
    def download(s, ctx, d):
        def dest(d, name):
            n = os.path.basename(name or "").lstrip(".") or "dosya"; a, b = os.path.splitext(n); i = 0
            while os.path.exists(p := os.path.join(s.dl(), a + ("-%d" % i if i else "") + b)): i += 1
            d.set_destination(GLib.filename_to_uri(p, None)); d.ad = os.path.basename(p); s.say("İndiriliyor: " + d.ad); return True
        d.connect("decide-destination", dest); d.connect("failed", lambda d, e: setattr(d, "hata", e.message)); d.connect("finished", lambda d: s.say("İndirilemedi: " + d.hata) if getattr(d, "hata", None) else s.say("İndirildi: " + getattr(d, "ad", ""), "Klasörü aç", lambda: subprocess.Popen(["thunar", s.dl()], start_new_session=True)))
    def key(s, _, e):
        c, k = e.state & Gdk.ModifierType.CONTROL_MASK, Gdk.keyval_name(e.keyval); f = {"t": lambda: s.tab(True), "w": lambda: s.close(s.w()), "l": s.url.grab_focus, "r": lambda: s.w().reload(), "d": s.mark, "h": s.history}.get(k) if c else {"F5": lambda: s.w().reload()}.get(k)
        if f: f(); return True

class App(Gtk.Application):
    def __init__(s): super().__init__(application_id="org.aeon.Tarayici", flags=Gio.ApplicationFlags.HANDLES_OPEN); s.waited = False
    def win(s): return (s.get_windows() or [None])[0] or Win(s)
    def do_activate(s):
        w = s.win()
        if "--bekle" in sys.argv and not s.waited: s.waited = True; w.realize(); return   # started with the desktop: load everything, show nothing
        w.nb.get_n_pages() or w.tab(True); w.present()
    def do_open(s, files, n, hint): w = s.win(); [w.tab(uri=f.get_uri()) for f in files]; w.present()
p = Gtk.CssProvider(); p.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 900)
GLib.set_prgname("org.aeon.Tarayici")
if __name__ == "__main__": App().run([a for a in sys.argv if a != "--bekle"])
