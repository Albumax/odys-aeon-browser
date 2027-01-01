"""READ ONLY: counts the pictures the display unit really switches to, per second, for N seconds (register 0x28/0x30/0x54/0x78 of VOP0)."""
import mmap, os, struct, sys, time
f = os.open("/dev/mem", os.O_RDONLY | os.O_SYNC); m = mmap.mmap(f, 4096, mmap.MAP_SHARED, mmap.PROT_READ, offset=0x1010C000)
r = lambda: tuple(struct.unpack_from("<I", m, a)[0] for a in (0x28, 0x54, 0x78)); last = r(); out = []
for s in range(int(sys.argv[1])):
    e = time.time() + 1; n = 0
    while time.time() < e:
        v = r()
        if v != last: n += 1; last = v
        time.sleep(0.004)
    out.append(n)
print(sys.argv[2], out)
