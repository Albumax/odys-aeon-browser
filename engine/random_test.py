#!/usr/bin/python3
"""WSL: random programs; interpreter and JIT must print the same. random_test.py SECONDS [SEED]"""
import random, subprocess, sys, time, os, concurrent.futures as cf
A = "/root/aeon/webkit"; S = A + "/sysroot"; L = A + "/yeni-jit"; W = A + "/ara/r"; os.makedirs(W, exist_ok=True)
end = time.time() + float(sys.argv[1]); seed0 = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(10**6)
V = ["0", "-0", "1", "-1", "3", "255", "2147483647", "-2147483648", "4294967296", "0.5", "-2.5", "1e300", "NaN", "Infinity", "'7'", "'ab'", "''", "null", "undefined", "true", "false"]
def gen(n):
    r = random.Random(n)
    def e(d):
        if d <= 0 or r.random() < .2: return r.choice(["a", "b", "x", "y", "i", "o.p", "o.q", "ar[i&7]", "ar[x&3]", "f8[i&3]", "u8[x&7]", "s[i&3]", "ar.length", r.choice(V), r.choice(V)])
        k = r.random()
        if k < .45: return f"({e(d-1)}{r.choice(['+','-','*','/','%','&','|','^','<<','>>','>>>'])}{e(d-1)})"
        if k < .6: return f"({e(d-1)}{r.choice(['<','<=','>','==','===','!=','!=='])}{e(d-1)}?{e(d-1)}:{e(d-1)})"
        if k < .8: return f"Math.{r.choice(['abs','floor','ceil','round','sqrt','trunc','fround','clz32','sign'])}({e(d-1)})"
        if k < .87: return f"Math.{r.choice(['imul','max','min'])}({e(d-1)},{e(d-1)})"
        if k < .93: return f"g({e(d-1)},{e(d-1)})"
        return f"({r.choice(['-','~','!','typeof ','+'])}({e(d-1)}))"
    def st(d):
        k = r.random()
        if k < .3: return f"{r.choice(['x','y'])}={e(3)};"
        if k < .45: return f"{r.choice(['o.p','o.q','o.r','o[k[i&3]]'])}={e(2)};"
        if k < .6: return f"{r.choice(['ar[i&7]','f8[i&3]','u8[x&7]','f4[i&3]','i4[y&3]'])}={e(2)};"
        if k < .7: return f"if({e(2)}){{{st(d-1) if d else ''}}}else{{{st(d-1) if d else ''}}}"
        if k < .76: return f"for(let j=0;j<{r.randint(1,4)};j++){{x=(x|0)+j;{st(d-1) if d else ''}}}"
        if k < .82: return f"try{{if((i&{r.choice([15,63])})==3)throw {e(1)};{st(d-1) if d else ''}}}catch(q){{y=typeof q;}}"
        if k < .87: return r.choice(["ar.push(i);if(ar.length>12)ar.length=4;", "ar.pop();", "ar=ar.slice(1).concat([x]);", "o={p:y,q:x};", "o.z=i;", "delete o.r;", "s=String(x).slice(0,6)+'qwe';"])
        if k < .9: return f"y=[{e(1)},{e(1)}].map(v=>v+1).join();"
        if k < .91: return "x=h(...[x,y,i]);"
        q = r.choice(["m", "m.keys()", "m.values()", "m.entries()", "t", "t.entries()", "t.values()", "s", "ar", "ar.entries()", "ar.keys()", "G(i&3)", "Object.entries(o)"])
        return r.choice([f"for(const v of {q}){{x+=String(v).length;{r.choice(['', 'if(x>99)break;', st(0) if d else ''])}}}",
            f"m.set({e(1)},{e(1)});t.add({e(1)});if(m.size>9)m.clear();if(t.size>9)t.clear();", "for(const n in o){o[n]=i;x+=n;}", f"for(const n in ar){{ar[n]={e(1)};}}",
            "for(const n in o){if(n in o)x=o[n];delete o.z;}", f"y=ar.slice().sort((a,b)=>a<b?1:a>b?-1:0).join();", f"{{const [p1,,p2=3,...p3]=ar;x=[p1,p2,p3.length].join();}}", f"{{const {{p,q,...z1}}=o;y=Object.keys(z1).join()+typeof p;}}",
            f"x=new C({e(1)}).al(i);", f"y=`${{x}}|${{{e(1)}}}`.slice(0,20);", f"switch(x){{case 1:y=2;break;case '7':y=3;break;default:y={e(1)};}}", "x=(c=>()=>c+=i)(i|0)();", f"y=BigInt(i|0)*3n;y=String(y);", f"ar.unshift(i);ar.shift();x=ar.indexOf(i);", "x=s.replace(/[a-m]/g,c=>c.toUpperCase()).split('E').length;", f"x=JSON.stringify([o.p,{e(1)}]);"])
    body = lambda m: "".join(st(2) for _ in range(m))
    return f"""let z=2166136261;function hs(v){{const t=Object.is(v,-0)?'-0':typeof v+String(v);for(let c=0;c<t.length;c++)z=Math.imul(z^t.charCodeAt(c),16777619)}}
function g(a,b){{return {r.choice(['a','b','(a|0)+(b|0)','a+b','a<b','a*1.5'])}}}function h(a,...b){{return b.length+(a|0)}}const k=['p','q','w','e'],m=new Map([[1,2],['a',3]]),t=new Set([1,'b']);function*G(n){{for(let c=0;c<n;c++)yield c*2}}class B0{{constructor(v){{this.v=v}}al(i){{return this.v}}}}class C extends B0{{#g=1;al(i){{return super.al(i)+this.#g+++i}}}}
let ar=[1,2,3.5,4,5,6,7,8],o={{p:1,q:2.5}},s='merhaba',f8=new Float64Array(4),f4=new Float32Array(4),u8=new Uint8Array(8),i4=new Int32Array(4);
function f(a,b,i){{let x=a,y=b;{body(r.randint(3,8))}return [x,y]}}
const V=[{",".join(V)}];for(let i=0;i<2500;i++){{let v;try{{v=f(i<900?i:V[i%{len(V)}],i<900?i*2:V[(i*7+1)%{len(V)}],i);}}catch(q){{v=[q.name,'h']}}hs(v[0]);hs(v[1]);if(typeof o!='object'||ar.length>99)break;if(i%500==0)print(z>>>0)}}
hs(JSON.stringify(o));hs(ar.join());hs([...m].join());hs([...t].join());hs(f8.join());hs(f4.join());hs(u8.join());hs(i4.join());print(z>>>0);"""
M = {"yorum": ["JSC_useJIT=0"], "tam": [], "hizli": ["JSC_thresholdForJITAfterWarmUp=10", "JSC_thresholdForJITSoon=10", "JSC_thresholdForOptimizeAfterWarmUp=40", "JSC_thresholdForOptimizeSoon=40", "JSC_thresholdForOptimizeAfterLongWarmUp=40", "JSC_useConcurrentJIT=0"]}
def run(p, m):
    c = ["qemu-arm-static", "-cpu", "cortex-a9", "-L", S, "-E", f"LD_LIBRARY_PATH={L}:{S}/usr/lib/arm-linux-gnueabihf"] + [x for o in M[m] for x in ("-E", o)] + [L + "/jsc", p]
    try: q = subprocess.run(c, capture_output=True, text=True, timeout=40); return (q.returncode, q.stdout)
    except subprocess.TimeoutExpired: return ("sure", "")
def one(n):
    if time.time() > end: return None
    p = f"{W}/{n}.js"; open(p, "w").write(gen(n)); a = {m: run(p, m) for m in M}
    if a["yorum"][0] != 0: return (n, "gecersiz " + str(a["yorum"][0]))
    bad = [m for m in ("tam", "hizli") if a[m] != a["yorum"]]
    if not bad: os.remove(p); return (n, "")
    return (n, "FARK " + ",".join(f"{m}:{a[m][0]}" for m in bad))
with cf.ThreadPoolExecutor(5) as ex: R = [x for x in ex.map(one, range(seed0, seed0 + 3000)) if x]
print("tohum", seed0, "|", len(R), "program,", sum(1 for x in R if x[1] == ""), "ayni"); [print(*x) for x in R if x[1]][:1]
