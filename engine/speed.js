// Speed of the script engine: same work as linux/debian/js_bench.py, plus longer mixed work whose answers are checked.
function T(f){let t=Date.now();let r=f();return [Date.now()-t,r]}
function fib(n){return n<2?n:fib(n-1)+fib(n-2)}
let is={
hesap:()=>fib(27),
dizi:()=>{let a=[];for(let i=0;i<150000;i++)a.push({x:i*7%1000,y:''+i});a.sort((p,q)=>p.x-q.x);return a.map(e=>e.y.length).reduce((p,q)=>p+q)},
metin:()=>{let s=JSON.stringify(Array.from({length:15000},(_,i)=>({id:i,ad:'k'+i})));JSON.parse(s);return s.replace(/k(\d)/g,'m$1').length},
kesir:()=>{let s=0;for(let i=1;i<2000000;i++)s+=Math.sqrt(i)/(i%7+1);return s.toFixed(3)},
harita:()=>{let m=new Map;for(let i=0;i<100000;i++)m.set('a'+i%5000,(m.get('a'+i%5000)||0)+i);let t=0;for(let v of m.values())t+=v;return t},
bit:()=>{let h=0x811c9dc5;for(let i=0;i<3000000;i++){h^=i&255;h=Math.imul(h,16777619)}return h>>>0},
bolme:()=>{let s=0;for(let i=1;i<1000000;i++)s=(s+(1234567890/i|0)%(i+3))|0;return s},
dizi32:()=>{let a=new Uint32Array(65536);for(let k=0;k<20;k++)for(let i=0;i<65536;i++)a[i]=a[(i*31+k)&65535]+i*k;return a.reduce((p,q)=>(p+q)>>>0)}};
for(let k in is){let [t,r]=T(is[k]);print(k+' '+t+' ms  -> '+r)}
