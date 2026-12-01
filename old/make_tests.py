"""Generate the three fit-test STLs with the same formulas as the .scad file."""
import struct, numpy as np
from collections import Counter

IN = 25.4
wf, hf, wb, hb, depth = 5.75*IN, 2.25*IN, 5.35*IN, 2.05*IN, 3.5*IN
floor_drop, r, clr, T = 1.5, 3.0, 1.0, 3.0
lerp = lambda a, b, f: a + (b - a) * f
pw = lambda z: lerp(wf, wb, z/depth) - 2*clr
ph = lambda z: lerp(hf, hb, z/depth) - 2*clr
cy = lambda z: -(floor_drop + (hf - hb)/2) * z/depth

def rrect(w, h, rad, n=16):
    pts = []
    for cx, cyy, a0 in [(w/2-rad, h/2-rad, 0), (-w/2+rad, h/2-rad, 90),
                        (-w/2+rad, -h/2+rad, 180), (w/2-rad, -h/2+rad, 270)]:
        for k in range(n + 1):
            a = np.radians(a0 + 90*k/n)
            pts.append((cx + rad*np.cos(a), cyy + rad*np.sin(a)))
    return np.array(pts)  # CCW

def ring(z):
    O, I = rrect(pw(z), ph(z), r), rrect(pw(z)-10, ph(z)-10, max(r-2, .5))
    n = len(O); tris = []
    P = lambda L, i, zz: (*L[i % n], zz)
    for i in range(n):
        j = i + 1
        tris += [(P(O,i,T), P(O,j,T), P(I,j,T)), (P(O,i,T), P(I,j,T), P(I,i,T))]
        tris += [(P(O,i,0), P(I,j,0), P(O,j,0)), (P(O,i,0), P(I,i,0), P(I,j,0))]
        tris += [(P(O,i,0), P(O,j,0), P(O,j,T)), (P(O,i,0), P(O,j,T), P(O,i,T))]
        tris += [(P(I,i,0), P(I,j,T), P(I,j,0)), (P(I,i,0), P(I,i,T), P(I,j,T))]
    return np.array(tris)

def prism(poly):
    n = len(poly); tris = []
    P = lambda i, zz: (*poly[i % n], zz)
    for i in range(1, n - 1):
        tris += [(P(0,T), P(i,T), P(i+1,T)), (P(0,0), P(i+1,0), P(i,0))]
    for i in range(n):
        tris += [(P(i,0), P(i+1,0), P(i+1,T)), (P(i,0), P(i+1,T), P(i,T))]
    return np.array(tris)

def check(t):
    vol = np.einsum('ij,ij->i', t[:,0], np.cross(t[:,1], t[:,2])).sum()/6
    e = Counter()
    for tri in np.round(t, 5):
        for a in range(3):
            e[(tuple(tri[a]), tuple(tri[(a+1) % 3]))] += 1
    ok = all(e.get((b, a), 0) == 1 and c == 1 for (a, b), c in e.items())
    return vol, ok

def write(name, t):
    nrm = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    with open(name, 'wb') as f:
        f.write(b'\0'*80 + struct.pack('<I', len(t)))
        for nn, tri in zip(nrm, t):
            f.write(struct.pack('<12fH', *nn, *tri.ravel(), 0))
    vol, ok = check(t)
    ext = t.reshape(-1, 3).max(0) - t.reshape(-1, 3).min(0)
    print(f"{name}: {ext.round(2)} mm, volume {vol/1000:.2f} cm3, watertight={ok}")

L = depth - 1
write('test_front_opening.stl', ring(0))
write('test_back_wall.stl', ring(L))
write('test_side_profile.stl', prism([(0, -ph(0)/2), (L, cy(L)-ph(L)/2), (L, cy(L)+ph(L)/2),
                                      (0, ph(0)/2), (-25, 10), (-25, -10)]))
for z in (0, 80, L):
    print(f"plug at depth {z:.0f}: {pw(z):.1f} x {ph(z):.1f}, centre {cy(z):+.1f}")
print("side taper/side deg:", np.degrees(np.arctan((wf-wb)/2/depth)).round(2),
      " ceiling drop at back:", round(floor_drop + (hf-hb), 2))
