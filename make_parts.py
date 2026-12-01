"""Build the plug, cradle and fit-test STLs. Same parameters as fitech_cubby_mount.scad.

Plug coordinates while modelling: xr = to YOUR RIGHT as you face the dash, y up, z = depth
into the dash from the bezel face, origin at the centre of the lip opening. Points are
mirrored (x = -xr) into a right-handed frame before meshing, so the STL is not mirrored.
"""
import numpy as np
from csg import hull, box, run_big_stack, to_mesh, check, write_stl

# ---- cubby, as measured ----
chrome_w_top, chrome_w_bot, chrome_h = 150, 159.5, 75   # chrome opening at the bezel face
chrome_left_off = 8          # chrome opening's left edge is this far left of the lip's (from photo)
lip_w, lip_h, lip_step = 125, 55, 2   # lip opening; ledge on top, bottom and left
lip_depth_tr, lip_depth_br = 35, 20   # bezel face to lip at the right-hand corners
lip_depth_min, lip_depth_max = 20, 35
lip_skew = 3                 # lip's right side: top is this much further left than bottom
# ---- plug ----
clearance, wall, face_t, flange_t, flange_lip, flange_r = 1.0, 3, 5, 3, 2, 1.5
# flange sized to sit just inside the chrome: 148 top, 154 bottom, 73 tall
flange_left_adj, flange_top_adj, flange_bot_adj = -4, -0.5, -5.5
flange_right_top_adj, flange_right_bot_adj = -2, -5.5
back_right_trim_top, back_right_trim_bot = 5, 5   # back section's right side, from the 2nd lip-ring fit
stageA_len = lip_depth_min - 4   # front block stops short of the shallowest part of the lip
plug_end = 80                    # depth reached by the plug (back wall is 105+ mm in)
draft = 1.5                      # degrees per side the plug narrows behind the lip
corner_r = 1
# back section slopes down behind the inner lip: floor at the rear is this far below the floor at the lip
slope_start = 24                 # deepest point of the lip along the floor (bottom left)
floor_drop_rear = 10
# ---- slide tabs ----
tab_x, tab_len, tab_root, tab_depth, slide_fit = 45, 20, 8, 4, 0.25
mount_dx, mount_dy = 5, 0        # cradle centre relative to the lip centre (centres it on the chrome)
# ---- handheld / cradle ----
hh_w, hh_h, hh_t, fit, hold_h = 152, 66.5, 14.75, 0.5, 55
plate_t, rail, lip, lip_bottom, lip_t, cable_w, cable_from_right = 3, 3, 3, 2, 1.5, 13, 44

SEG = 10
lerp = lambda a, b, f: a + (b - a) * f

chrome_lx = -lip_w / 2 - chrome_left_off
chrome_rt, chrome_rb = chrome_lx + chrome_w_top, chrome_lx + chrome_w_bot
# right wall of the chrome funnel, assumed straight from the face to the lip
funnel_rt = lambda z: lerp(chrome_rt, lip_w / 2 - lip_skew, min(z / lip_depth_tr, 1))
funnel_rb = lambda z: lerp(chrome_rb, lip_w / 2, min(z / lip_depth_br, 1))

slot_len, slot_root, slot_d = 2 * tab_len + 0.5, tab_root + 2 * slide_fit, tab_depth + 0.3
cr_w, cr_h = hh_w + 2 * (fit + rail), hold_h + rail
cr_top = plate_t + hh_t + fit + lip_t
cable_x = hh_w / 2 - cable_from_right
cr_my = cr_h / 2


def quad(lx, rt, rb, yt, yb, r):
    """Rounded quadrilateral: vertical left side, possibly slanted right side. CCW points."""
    P = np.array([(lx, yb), (rb, yb), (rt, yt), (lx, yt)], float)
    n = len(P)
    # inset by r, then sweep arcs around the inset corners
    def inset_line(i):
        a, b = P[i], P[(i + 1) % n]
        d = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-d[1], d[0]])          # inward normal for CCW
        return a + nrm * r, d, nrm
    lines = [inset_line(i) for i in range(n)]
    pts = []
    for i in range(n):
        (p1, d1, n1), (p2, d2, n2) = lines[i - 1], lines[i]
        A = np.array([d1, -d2]).T
        t = np.linalg.solve(A, p2 - p1)
        c = p1 + d1 * t[0]
        a0, a1 = np.arctan2(-n1[1], -n1[0]), np.arctan2(-n2[1], -n2[0])
        if a1 < a0:
            a1 += 2 * np.pi
        for k in range(SEG + 1):
            a = lerp(a0, a1, k / SEG)
            pts.append(c + r * np.array([np.cos(a), np.sin(a)]))
    return pts


def at(z, pts2d):
    return [(-x, y, z) for x, y in pts2d]      # mirror into the right-handed plug frame


shrink = lambda z: max(0.0, z - lip_depth_max) * np.tan(np.radians(draft))
# centre-line drop; includes the draft so the FLOOR ends exactly floor_drop_rear lower at plug_end
drop = lambda z: max(0.0, z - slope_start) * (floor_drop_rear + shrink(plug_end)) / (plug_end - slope_start)


def B_prof(z, inset=0.0):
    t = shrink(z) + clearance + inset
    d = drop(z)
    hw, hh = lip_w / 2 - t, lip_h / 2 - t
    # lean scales with height so the slanted side stays parallel as the section tapers
    sk = (lip_skew + back_right_trim_top - back_right_trim_bot) * hh / (lip_h / 2)
    return quad(-hw, hw - back_right_trim_bot - sk, hw - back_right_trim_bot, hh - d, -hh - d,
                max(corner_r - inset, 0.5))


def stageB(z0, z1, inset=0.0):
    # one straight loft per segment between the bends (slope start, end of the lip)
    zs = [z0] + [b for b in (slope_start, lip_depth_max) if z0 < b < z1] + [z1]
    s = None
    for a, b in zip(zs, zs[1:]):
        seg = hull(at(a, B_prof(a, inset)) + at(b, B_prof(b, inset)))
        s = seg if s is None else s + seg
    return s


def stageA(z0, z1, inset=0.0):
    c = clearance + inset
    lx = -lip_w / 2 - lip_step + c
    yt = lip_h / 2 + lip_step - c
    rt, rb = funnel_rt(stageA_len) - c, funnel_rb(stageA_len) - c
    q = quad(lx, rt, rb, yt, -yt, max(corner_r - inset, 0.5))
    return hull(at(z0, q) + at(z1, q))


def flange():
    o = flange_lip
    q = quad(chrome_lx - o - flange_left_adj, chrome_rt + o + flange_right_top_adj, chrome_rb + o + flange_right_bot_adj,
             chrome_h / 2 + o + flange_top_adj, -chrome_h / 2 - o - flange_bot_adj, flange_r)
    return hull(at(-flange_t, q) + at(0, q))


def tab_pockets(solid):
    yb, zf, e = mount_dy - slot_len / 2, -flange_t, 0.5
    for sx in (-1, 1):
        x = -(mount_dx + sx * tab_x)
        prof = [(-slot_root/2 + e, zf - e), (slot_root/2 - e, zf - e),
                (slot_root/2 + slot_d, zf + slot_d), (-slot_root/2 - slot_d, zf + slot_d)]
        dove = hull([(x + px, y, pz) for px, pz in prof for y in (yb, yb + tab_len + 0.2)])
        entry = box(x - slot_root/2 - slot_d, x + slot_root/2 + slot_d,
                    yb + tab_len, yb + slot_len, zf - e, zf + slot_d)
        solid = solid - dove - entry
    return solid


on_bed = lambda s: s.transformed(lambda v: v + np.array([0, 0, flange_t]))


def build_plug():
    s = flange() + stageA(-1.5, stageA_len) + stageB(-1, plug_end)
    zs = [face_t, slope_start, lip_depth_max, plug_end + 1]
    for a, b in zip(zs, zs[1:]):
        s = s - stageB(a, b, inset=wall)
    return on_bed(tab_pockets(s))


def build_test_front():
    """Front 30 mm of the plug as a thin shell: checks flange, front block and lip entry."""
    s = flange() + stageA(-1.5, stageA_len) + stageB(-1, 30)
    s = s - stageA(-4, stageA_len - 2, inset=2) - stageB(-4, slope_start, inset=2) - stageB(slope_start, 31, inset=2)
    return on_bed(s)


def build_test_lip_ring():
    """Largest section of the plug's back half. Push it through the lip and 80 mm deep."""
    s = stageB(0, 3) - stageB(-1, 4, inset=5)
    return s


def build_cradle():
    W = cr_w / 2
    s = box(-W, W, 0, cr_h, 0, plate_t)
    s = s + box(-W, W, 0, rail, 0, cr_top)
    s = s + box(-W, W, 0, rail + lip_bottom, cr_top - lip_t, cr_top)
    for sg in (-1, 1):
        s = s + box(*sorted((sg*W, sg*(W - rail))), 0, cr_h, 0, cr_top)
        s = s + box(*sorted((sg*W, sg*(W - rail - lip))), 0, cr_h, cr_top - lip_t, cr_top)
    y0 = cr_my - slot_len / 2
    y1, y2 = y0 + tab_depth, y0 + tab_len
    r2, d = tab_root / 2, tab_depth
    for sx in (-1, 1):
        x = sx * tab_x
        pts = [(x + sg*(r2 - 1), y0 - 1, 1) for sg in (-1, 1)] + \
              [(x + sg*(r2 + d), yy, -d) for sg in (-1, 1) for yy in (y1, y2)] + \
              [(x + sg*(r2 - 1), y2, 1) for sg in (-1, 1)]
        s = s + hull(pts)
    s = s - box(cable_x - cable_w/2, cable_x + cable_w/2, -1, rail + lip + 2, plate_t, cr_top + 1)
    return s.transformed(lambda v: np.c_[v[:, 0], -v[:, 2], v[:, 1]])


if __name__ == "__main__":
    import sys
    parts = {"cubby_plug": build_plug, "handheld_cradle": build_cradle,
             "test_plug_front": build_test_front, "test_lip_ring": build_test_lip_ring}
    for name in sys.argv[1:] or parts:
        solid = run_big_stack(parts[name])
        T = to_mesh(solid)
        vol, bad = check(T)
        P = T.reshape(-1, 3)
        print(f"{name}: {len(T)} tris, size {np.round(P.max(0) - P.min(0), 2)} mm, "
              f"min z {P[:, 2].min():.3f}, volume {vol/1000:.2f} cm3, bad edges {bad}")
        write_stl(f"{name}.stl", T, name)
        np.save(f"/tmp/claude-0/{name}.npy", T)
