"""Minimal BSP-tree CSG (port of Evan Wallace's csg.js) plus STL export helpers."""
import sys, threading, struct
import numpy as np
from scipy.spatial import ConvexHull

EPS = 1e-6
COPLANAR, FRONT, BACK, SPANNING = 0, 1, 2, 3


class Plane:
    __slots__ = ("n", "w")

    def __init__(self, n, w):
        self.n, self.w = n, w

    @staticmethod
    def from_points(a, b, c):
        n = np.cross(b - a, c - a)
        n = n / np.linalg.norm(n)
        return Plane(n, float(n @ a))

    def flipped(self):
        return Plane(-self.n, -self.w)

    def split(self, poly, cf, cb, f, b):
        ts = poly.v @ self.n - self.w
        types = np.where(ts < -EPS, BACK, np.where(ts > EPS, FRONT, COPLANAR))
        ptype = int(np.bitwise_or.reduce(types))
        if ptype == COPLANAR:
            (cf if self.n @ poly.plane.n > 0 else cb).append(poly)
        elif ptype == FRONT:
            f.append(poly)
        elif ptype == BACK:
            b.append(poly)
        else:
            fv, bv = [], []
            n = len(poly.v)
            for i in range(n):
                j = (i + 1) % n
                ti, tj = types[i], types[j]
                vi, vj = poly.v[i], poly.v[j]
                if ti != BACK:
                    fv.append(vi)
                if ti != FRONT:
                    bv.append(vi)
                if (ti | tj) == SPANNING:
                    t = (self.w - self.n @ vi) / (self.n @ (vj - vi))
                    v = vi + (vj - vi) * t
                    fv.append(v); bv.append(v)
            if len(fv) >= 3:
                f.append(Polygon(np.array(fv), poly.plane))
            if len(bv) >= 3:
                b.append(Polygon(np.array(bv), poly.plane))


class Polygon:
    __slots__ = ("v", "plane")

    def __init__(self, v, plane=None):
        self.v = v
        self.plane = plane or Plane.from_points(v[0], v[1], v[2])

    def flipped(self):
        return Polygon(self.v[::-1].copy(), self.plane.flipped())


class Node:
    __slots__ = ("plane", "front", "back", "polys")

    def __init__(self, polys=None):
        self.plane = self.front = self.back = None
        self.polys = []
        if polys:
            self.build(polys)

    def invert(self):
        self.polys = [p.flipped() for p in self.polys]
        self.plane = self.plane.flipped()
        if self.front: self.front.invert()
        if self.back: self.back.invert()
        self.front, self.back = self.back, self.front

    def clip_polys(self, polys):
        if self.plane is None:
            return list(polys)
        f, b = [], []
        for p in polys:
            self.plane.split(p, f, b, f, b)
        if self.front: f = self.front.clip_polys(f)
        b = self.back.clip_polys(b) if self.back else []
        return f + b

    def clip_to(self, bsp):
        self.polys = bsp.clip_polys(self.polys)
        if self.front: self.front.clip_to(bsp)
        if self.back: self.back.clip_to(bsp)

    def all_polys(self):
        out = list(self.polys)
        if self.front: out += self.front.all_polys()
        if self.back: out += self.back.all_polys()
        return out

    def build(self, polys):
        if not polys:
            return
        if self.plane is None:
            self.plane = polys[0].plane
        f, b = [], []
        for p in polys:
            self.plane.split(p, self.polys, self.polys, f, b)
        if f:
            self.front = self.front or Node()
            self.front.build(f)
        if b:
            self.back = self.back or Node()
            self.back.build(b)


class Solid:
    def __init__(self, polys):
        self.polys = polys

    def __add__(self, o):
        a, b = Node(self.polys), Node(o.polys)
        a.clip_to(b); b.clip_to(a); b.invert(); b.clip_to(a); b.invert()
        a.build(b.all_polys())
        return Solid(a.all_polys())

    def __sub__(self, o):
        a, b = Node(self.polys), Node(o.polys)
        a.invert(); a.clip_to(b); b.clip_to(a); b.invert(); b.clip_to(a); b.invert()
        a.build(b.all_polys()); a.invert()
        return Solid(a.all_polys())

    def transformed(self, f):
        return Solid([Polygon(f(p.v)) for p in self.polys])


def hull(points):
    """Convex polyhedron from a point cloud, with coplanar facets merged into polygons."""
    pts = np.asarray(points, float)
    h = ConvexHull(pts)
    groups = {}
    for eq, simp in zip(h.equations, h.simplices):
        key = tuple(np.round(eq, 6))
        groups.setdefault(key, set()).update(simp)
    polys = []
    for key, idx in groups.items():
        n = np.array(key[:3]); v = pts[list(idx)]
        c = v.mean(0)
        u = v[0] - c; u /= np.linalg.norm(u); w = np.cross(n, u)
        ang = np.arctan2((v - c) @ w, (v - c) @ u)
        v = v[np.argsort(ang)]
        # drop collinear points
        keep = []
        for i in range(len(v)):
            a, b_, c_ = v[i - 1], v[i], v[(i + 1) % len(v)]
            if np.linalg.norm(np.cross(b_ - a, c_ - b_)) > 1e-9:
                keep.append(b_)
        v = np.array(keep)
        poly = Polygon(v)
        if poly.plane.n @ n < 0:
            poly = Polygon(v[::-1].copy())
        polys.append(poly)
    return Solid(polys)


def box(x0, x1, y0, y1, z0, z1):
    return hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])


def run_big_stack(fn):
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(512 * 1024 * 1024)
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("r", fn()))
    t.start(); t.join()
    return out["r"]


def to_mesh(solid, q=1e-4):
    """Weld vertices, remove T-junctions, triangulate each convex polygon around its centre."""
    polys = []
    for p in solid.polys:
        v = np.round(p.v / q).astype(np.int64)
        keep = [i for i in range(len(v)) if not np.array_equal(v[i], v[i - 1])]
        if len(keep) >= 3:
            polys.append(v[keep])
    allv = np.unique(np.concatenate(polys), axis=0)
    cell = 2000  # spatial hash, units of q (0.2 mm)
    grid = {}
    for v in allv:
        grid.setdefault(tuple(v // cell), []).append(v)

    def on_segment(a, b):
        lo, hi = np.minimum(a, b) // cell, np.maximum(a, b) // cell
        found = []
        for i in range(lo[0], hi[0] + 1):
            for j in range(lo[1], hi[1] + 1):
                for k in range(lo[2], hi[2] + 1):
                    found += grid.get((i, j, k), [])
        if not found:
            return []
        P = np.array(found); d = (b - a).astype(float); L2 = d @ d
        t = ((P - a) @ d) / L2
        m = (t > 1e-9) & (t < 1 - 1e-9)
        P, t = P[m], t[m]
        if not len(P):
            return []
        dist = np.linalg.norm(np.cross(P - a, d), axis=1) / np.sqrt(L2)
        m = dist < 1.5
        return [p for _, p in sorted(zip(t[m], [tuple(x) for x in P[m]]))]

    tris = []
    for v in polys:
        ring = []
        for i in range(len(v)):
            a, b = v[i], v[(i + 1) % len(v)]
            ring.append(tuple(a))
            ring += on_segment(a, b)
        # drop consecutive duplicates
        ring = [p for i, p in enumerate(ring) if p != ring[i - 1]]
        if len(ring) < 3:
            continue
        R = np.array(ring, float) * q
        c = R.mean(0)
        for i in range(len(R)):
            tris.append((c, R[i], R[(i + 1) % len(R)]))
    T = np.array(tris)
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    return T[area > 1e-10]


def check(T, q=1e-4):
    from collections import Counter
    K = np.round(T / q).astype(np.int64)
    e = Counter()
    for t in K:
        for a in range(3):
            e[(tuple(t[a]), tuple(t[(a + 1) % 3]))] += 1
    bad = sum(1 for (a, b), c in e.items() if c != 1 or e.get((b, a), 0) != 1)
    vol = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6
    return vol, bad


def write_stl(path, T, name):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b"\0") + struct.pack("<I", len(T)))
        for nn, t in zip(n.astype(np.float32), T.astype(np.float32)):
            f.write(struct.pack("<12fH", *nn, *t.ravel(), 0))
