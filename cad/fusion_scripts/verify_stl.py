"""Watertight / volume / Prusa MK3 fit check of every exported STL (stdlib only)."""
import glob, os, struct, sys
from collections import Counter
ok = True
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../exports/*.stl"))):
    d = open(f, "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    assert len(d) == 84 + 50 * n, f
    E, V, lo, hi = Counter(), 0.0, [1e9] * 3, [-1e9] * 3
    for i in range(n):
        v = struct.unpack("<9f", d[96 + 50 * i:132 + 50 * i])
        t = [v[0:3], v[3:6], v[6:9]]
        for p in t:
            lo = [min(a, b) for a, b in zip(lo, p)]; hi = [max(a, b) for a, b in zip(hi, p)]
        k = [tuple(round(c, 4) for c in p) for p in t]
        for a in range(3):
            E[(k[a], k[(a + 1) % 3])] += 1
        a, b, c = t
        V += (a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0]) + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6
    # closed, consistently oriented: every directed edge is matched by its reverse
    bad = sum(1 for (a, b), m in E.items() if a != b and E[(b, a)] != m)
    s = [round(h - l, 2) for h, l in zip(hi, lo)]
    fit = sorted(s[:2]) <= [210, 250] and s[2] <= 210 and max(s[:2]) <= 250 and min(s[:2]) <= 210
    ok &= bad == 0 and fit and V > 0
    print(f"{os.path.basename(f):48} tris {n:6} open-edges {bad} size {s} vol {V:9.1f} fit {fit}")
print("ALL OK" if ok else "PROBLEM"); sys.exit(not ok)
