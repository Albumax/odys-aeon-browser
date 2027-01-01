"""On the tablet as root: every second, which threads of ALL programs use the CPU (>= 6 %), and what the page thread waits for. is_parcaciklari.py SECONDS [START_AFTER]"""
import collections, os, re, sys, time
time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 0)
def oku():
    r = {}
    for p in os.listdir("/proc"):
        if not p.isdigit(): continue
        try: c = open("/proc/%s/comm" % p).read().strip(); T = os.listdir("/proc/%s/task" % p)
        except OSError: continue
        for t in T:
            try: n, f = re.match(r"\d+ \((.*)\) (.*)", open("/proc/%s/task/%s/stat" % (p, t)).read(), re.S).groups()
            except (OSError, AttributeError): continue
            f = f.split(); r[t] = (c, n, int(f[11]) + int(f[12]), f[0])
    return r
a = oku(); t = t0 = time.time()
for i in range(int(sys.argv[1])):
    time.sleep(max(0, t0 + i + 1 - time.time())); b = oku(); n = time.time(); c = collections.Counter()
    for k, v in b.items():
        d = v[2] - (a[k][2] if k in a else 0)
        if d > 0: c[v[0] + ("" if v[0] == v[1] else ":" + v[1])] += d / (n - t)
    m = [v for k, v in b.items() if v[0] == "WebKitWebProces" and v[1] == v[0]]
    print("%2d [%s]" % (i, "".join(x[3] for x in m)), "  ".join("%s %.0f" % x for x in c.most_common(7) if x[1] >= 6), flush=True); a, t = b, n
