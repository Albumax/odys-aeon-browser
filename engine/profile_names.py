"""WSL: names for `perf script -F time,ip,dso` output. profile_names.py FILE WEBKIT_BASE_HEX JSC_BASE_HEX (first address of each library in /proc/PID/maps)"""
import bisect, collections, re, subprocess, sys
D = "/root/aeon/webkit/derleme/lib/"
def tab(f):
    r = sorted((int(a, 16) & ~1, n) for a, t, n in (l.split(" ", 2) for l in subprocess.run(["nm", "-C", "--defined-only", D + f], capture_output=True, text=True).stdout.splitlines() if l.count(" ") > 1) if t in "tTwWuiV" and not n.startswith("$"))
    return [a for a, _ in r], [n for _, n in r]
import glob
W = tab(glob.glob(D + "../lib/libwebkit2gtk-4.1.so.0.24.8")[0][len(D):]); J = tab("libjavascriptcoregtk-4.1.so.0.11.12"); print("semboller", len(W[0]), len(J[0]))
B = {"libwebkit2gtk": (int(sys.argv[2], 16), W), "libjavascriptcore": (int(sys.argv[3], 16), J)}; c = collections.Counter(); n = 0; saniye = collections.defaultdict(collections.Counter); t0 = None
for l in open(sys.argv[1]):
    m = re.match(r"\s*([\d.]+):\s+([0-9a-f]+) \((.*)\)", l)
    if not m: continue
    n += 1; t = float(m[1]); t0 = t0 or t; k = m[3].split("/")[-1]
    for b, (base, (A, N)) in B.items():
        if k.startswith(b): i = bisect.bisect_right(A, int(m[2], 16) - base) - 1; k = ("W " if b[3] == "w" else "J ") + (N[i] if i >= 0 else "?"); break
    k = re.sub(r"\(.*", "", k)[:115]; c[k] += 1; saniye[int(t - t0)][k] += 1
print(n)
for k, v in c.most_common(60): print("%5.1f%% %s" % (v * 100 / n, k))
for s in sorted(saniye): print(s, "; ".join("%s %d" % (k[-45:], v) for k, v in saniye[s].most_common(4)))
