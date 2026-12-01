"""FiTech handheld cubby mount for a 1987 Chevy V20 - Fusion script.

Builds two components in a new design, as solid B-rep bodies:
  Cubby Plug       - flange, front block, tapered hollow back section, two dovetail pockets
  Handheld Cradle  - tray for the handheld with two dovetail tabs, shown hooked onto the plug

Coordinates: the bezel face is at Z = 0 and the plug runs into the dash along +Z.
Looking at the flange face from the -Z side (from the driver's seat), the slanted
chrome side is on your right. All values below are millimetres.
"""
import math
import traceback

try:
    import adsk.core
    import adsk.fusion
except ImportError:          # lets the geometry helpers be tested outside Fusion
    adsk = None

# ---------------- cubby, as measured ----------------
chrome_w_top, chrome_w_bot, chrome_h = 150, 159.5, 75
chrome_left_off = 8
lip_w, lip_h, lip_step = 125, 55, 2
lip_depth_tr, lip_depth_br = 35, 20
lip_depth_min, lip_depth_max = 20, 35
lip_skew = 3            # lip's right side: top is this much further left than bottom
# ---------------- plug ----------------
clearance, wall, face_t, flange_t, flange_lip, flange_r = 1.0, 3, 5, 3, 2, 1.5
# flange sized to sit just inside the chrome: 148 top, 154 bottom, 73 tall
flange_left_adj, flange_top_adj, flange_bot_adj = -4, -0.5, -5.5
flange_right_top_adj, flange_right_bot_adj = -2, -5.5
back_right_trim_top, back_right_trim_bot = 5, 5   # back section's right side, from the 2nd lip-ring fit
stageA_len = lip_depth_min - 4
plug_end = 80
draft = 1.5
corner_r = 1
slope_start = 24        # back section slopes down from the inner lip
floor_drop_rear = 10    # floor at the rear is this far below the floor at the lip
# ---------------- slide tabs ----------------
tab_x, tab_len, tab_root, tab_depth, slide_fit = 45, 20, 8, 4, 0.25
mount_dx, mount_dy = 5, 0
# ---------------- handheld / cradle ----------------
hh_w, hh_h, hh_t, fit, hold_h = 152, 66.5, 14.75, 0.5, 55
plate_t, rail, lip, lip_bottom, lip_t, cable_w, cable_from_right = 3, 3, 3, 2, 1.5, 13, 44

# ---------------- derived ----------------
def lerp(a, b, f):
    return a + (b - a) * f

chrome_lx = -lip_w / 2 - chrome_left_off
chrome_rt = chrome_lx + chrome_w_top
chrome_rb = chrome_lx + chrome_w_bot

def funnel_rt(z):
    return lerp(chrome_rt, lip_w / 2 - lip_skew, min(z / lip_depth_tr, 1))

def funnel_rb(z):
    return lerp(chrome_rb, lip_w / 2, min(z / lip_depth_br, 1))

slot_len = 2 * tab_len + 0.5
slot_root = tab_root + 2 * slide_fit
slot_d = tab_depth + 0.3
cr_w = hh_w + 2 * (fit + rail)
cr_h = hold_h + rail
cr_top = plate_t + hh_t + fit + lip_t
cable_x = hh_w / 2 - cable_from_right
cr_my = cr_h / 2

# Profiles are written with xr = to YOUR right facing the dash; Fusion X = -xr.
def quad(lx, rt, rb, yt, yb):
    return [(lx, yb), (rb, yb), (rt, yt), (lx, yt)]

def shrink(z):
    return max(0.0, z - lip_depth_max) * math.tan(math.radians(draft))

def drop(z):
    return max(0.0, z - slope_start) * (floor_drop_rear + shrink(plug_end)) / (plug_end - slope_start)

def B_quad(z, inset=0.0):
    t = shrink(z) + clearance + inset
    dd = drop(z)
    hw, hh = lip_w / 2 - t, lip_h / 2 - t
    sk = (lip_skew + back_right_trim_top - back_right_trim_bot) * hh / (lip_h / 2)
    return (quad(-hw, hw - back_right_trim_bot - sk, hw - back_right_trim_bot, hh - dd, -hh - dd),
            max(corner_r - inset, 0.5))

def A_quad():
    c = clearance
    yt = lip_h / 2 + lip_step - c
    return quad(-lip_w / 2 - lip_step + c, funnel_rt(stageA_len) - c,
                funnel_rb(stageA_len) - c, yt, -yt), corner_r

def flange_quad():
    o = flange_lip
    return quad(chrome_lx - o - flange_left_adj, chrome_rt + o + flange_right_top_adj, chrome_rb + o + flange_right_bot_adj,
                chrome_h / 2 + o + flange_top_adj,
                -chrome_h / 2 - o - flange_bot_adj), flange_r

def fillet_corners(pts_xr, r):
    """Mirror to Fusion X, order CCW, and return per corner (centre, tangent_in, tangent_out, sweep)."""
    P = [(-x, y) for x, y in pts_xr][::-1]
    n = len(P)
    out = []
    for i in range(n):
        pv, cu, nx = P[i - 1], P[i], P[(i + 1) % n]
        d1 = (cu[0] - pv[0], cu[1] - pv[1]); l1 = math.hypot(*d1); d1 = (d1[0] / l1, d1[1] / l1)
        d2 = (nx[0] - cu[0], nx[1] - cu[1]); l2 = math.hypot(*d2); d2 = (d2[0] / l2, d2[1] / l2)
        n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
        a = (pv[0] + n1[0] * r, pv[1] + n1[1] * r)
        b = (cu[0] + n2[0] * r, cu[1] + n2[1] * r)
        w = (b[0] - a[0], b[1] - a[1])
        det = -d1[0] * d2[1] + d2[0] * d1[1]
        s = (w[0] * -d2[1] + d2[0] * w[1]) / det
        c = (a[0] + d1[0] * s, a[1] + d1[1] * s)
        t_in = (c[0] - n1[0] * r, c[1] - n1[1] * r)
        t_out = (c[0] - n2[0] * r, c[1] - n2[1] * r)
        sweep = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        out.append((c, t_in, t_out, sweep))
    return out


# ---------------- Fusion helpers ----------------
def P(x, y, z):
    return adsk.core.Point3D.create(x / 10.0, y / 10.0, z / 10.0)

def V(mm):
    return adsk.core.ValueInput.createByReal(mm / 10.0)

def plane_at(comp, axis, value):
    """Construction plane normal to axis ('x', 'y' or 'z') at the given model coordinate."""
    base = {'x': comp.yZConstructionPlane, 'y': comp.xZConstructionPlane,
            'z': comp.xYConstructionPlane}[axis]
    if abs(value) < 1e-9:
        return base
    idx = 'xyz'.index(axis)
    planes = comp.constructionPlanes
    for sign in (1, -1):
        inp = planes.createInput()
        inp.setByOffset(base, V(sign * value))
        pl = planes.add(inp)
        o = pl.geometry.origin
        if abs([o.x, o.y, o.z][idx] * 10 - value) < 1e-4:
            return pl
        pl.deleteMe()
    raise RuntimeError('could not place plane')

def sk_pt(sk, x, y, z):
    return sk.modelToSketchSpace(P(x, y, z))

def nearest(arc, xy, sk, z):
    target = sk_pt(sk, xy[0], xy[1], z)
    a, b = arc.startSketchPoint, arc.endSketchPoint
    return a if a.geometry.distanceTo(target) <= b.geometry.distanceTo(target) else b

def rounded_profile(comp, z, quad_r):
    pts_xr, r = quad_r
    sk = comp.sketches.add(plane_at(comp, 'z', z))
    arcs_api = sk.sketchCurves.sketchArcs
    corners = fillet_corners(pts_xr, r)
    arcs = []
    for c, t_in, t_out, sweep in corners:
        arcs.append(arcs_api.addByCenterStartSweep(sk_pt(sk, c[0], c[1], z),
                                                   sk_pt(sk, t_in[0], t_in[1], z), sweep))
    lines = sk.sketchCurves.sketchLines
    n = len(arcs)
    for i in range(n):
        j = (i + 1) % n
        lines.addByTwoPoints(nearest(arcs[i], corners[i][2], sk, z),
                             nearest(arcs[j], corners[j][1], sk, z))
    return sk.profiles.item(0)

def polygon_profile(comp, axis, value, pts3d):
    sk = comp.sketches.add(plane_at(comp, axis, value))
    lines = sk.sketchCurves.sketchLines
    sp = [sk_pt(sk, *p) for p in pts3d]
    first = prev = None
    for i in range(len(sp)):
        a = prev.endSketchPoint if prev else sp[0]
        b = first.startSketchPoint if (i == len(sp) - 1 and first) else sp[(i + 1) % len(sp)]
        ln = lines.addByTwoPoints(a, b)
        first = first or ln
        prev = ln
    return sk.profiles.item(0)

def extrude_z(comp, prof, length, op):
    return comp.features.extrudeFeatures.addSimple(prof, V(length), op)

def extrude_sym(comp, prof, length, op):
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, op)
    inp.setSymmetricExtent(V(length), True)
    return ext.add(inp)

def loft(comp, profs, op):
    lf = comp.features.loftFeatures
    inp = lf.createInput(op)
    for p in profs:
        inp.loftSections.add(p)
    return lf.add(inp)

def box(comp, x0, x1, y0, y1, z0, z1, op):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    sk = comp.sketches.add(plane_at(comp, 'z', z0))
    sk.sketchCurves.sketchLines.addTwoPointRectangle(sk_pt(sk, x0, y0, z0), sk_pt(sk, x1, y1, z0))
    return extrude_z(comp, sk.profiles.item(0), z1 - z0, op)


# ---------------- parts ----------------
def build_plug(comp):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

    extrude_z(comp, rounded_profile(comp, -flange_t, flange_quad()), flange_t, NEW)
    extrude_z(comp, rounded_profile(comp, 0, A_quad()), stageA_len, JOIN)
    extrude_z(comp, rounded_profile(comp, 0, B_quad(0)), slope_start, JOIN)
    for a, b in ((slope_start, lip_depth_max), (lip_depth_max, plug_end)):
        loft(comp, [rounded_profile(comp, a, B_quad(a)), rounded_profile(comp, b, B_quad(b))], JOIN)
    # hollow, open at the back
    extrude_z(comp, rounded_profile(comp, face_t, B_quad(face_t, wall)),
              slope_start - face_t, CUT)
    for a, b in ((slope_start, lip_depth_max), (lip_depth_max, plug_end + 1)):
        loft(comp, [rounded_profile(comp, a, B_quad(a, wall)),
                    rounded_profile(comp, b, B_quad(b, wall))], CUT)
    # keyhole pockets: dovetail lower half, wide entry upper half
    yb, zf, e = mount_dy - slot_len / 2, -flange_t, 0.5
    for sx in (-1, 1):
        xc = -(mount_dx + sx * tab_x)
        ymid = yb + (tab_len + 0.2) / 2
        prof = polygon_profile(comp, 'y', ymid, [
            (xc - (slot_root / 2 - e), ymid, zf - e), (xc + (slot_root / 2 - e), ymid, zf - e),
            (xc + slot_root / 2 + slot_d, ymid, zf + slot_d),
            (xc - slot_root / 2 - slot_d, ymid, zf + slot_d)])
        extrude_sym(comp, prof, tab_len + 0.2, CUT)
        hw = slot_root / 2 + slot_d
        box(comp, xc - hw, xc + hw, yb + tab_len, yb + slot_len, zf - e, zf + slot_d, CUT)


def build_cradle(comp):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

    # cradle frame: cx = right facing the screen, cy = up, cz = toward you (back at 0)
    def F(cx, cy, cz):
        return (-(cx + mount_dx), cy + mount_dy - cr_my, -flange_t - cz)

    def cbox(x0, x1, y0, y1, z0, z1, op):
        a, b = F(x0, y0, z0), F(x1, y1, z1)
        return box(comp, a[0], b[0], a[1], b[1], a[2], b[2], op)

    W = cr_w / 2
    cbox(-W, W, 0, cr_h, 0, plate_t, NEW)
    cbox(-W, W, 0, rail, 0, cr_top, JOIN)
    cbox(-W, W, 0, rail + lip_bottom, cr_top - lip_t, cr_top, JOIN)
    for s in (-1, 1):
        cbox(s * W, s * (W - rail), 0, cr_h, 0, cr_top, JOIN)
        cbox(s * W, s * (W - rail - lip), 0, cr_h, cr_top - lip_t, cr_top, JOIN)

    y0 = cr_my - slot_len / 2
    r2, d = tab_root / 2, tab_depth
    for sx in (-1, 1):
        x = sx * tab_x
        ymid = y0 + tab_len / 2
        fy = F(0, ymid, 0)[1]
        pts = [F(x - (r2 - 0.5), ymid, 0.5), F(x + (r2 - 0.5), ymid, 0.5),
               F(x + r2 + d, ymid, -d), F(x - r2 - d, ymid, -d)]
        extrude_sym(comp, polygon_profile(comp, 'y', fy, pts), tab_len, JOIN)
        # 45-degree lead-in ramp at the bottom end (prints without supports)
        fx = F(x, 0, 0)[0]
        tri = [F(x, y0 - 1, 0), F(x, y0, 0), F(x, y0 + d + 0.01, -d - 0.01), F(x, y0 - 1, -d - 0.01)]
        extrude_sym(comp, polygon_profile(comp, 'x', fx, tri), 2 * (r2 + d) + 2, CUT)

    cbox(cable_x - cable_w / 2, cable_x + cable_w / 2, -1, rail + lip + 2, plate_t, cr_top + 1, CUT)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        doc.name = 'FiTech Cubby Mount'
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent

        plug_occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        plug_occ.component.name = 'Cubby Plug'
        build_plug(plug_occ.component)

        cradle_occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        cradle_occ.component.name = 'Handheld Cradle'
        build_cradle(cradle_occ.component)

        app.activeViewport.fit()
    except Exception:
        if ui:
            ui.messageBox('FiTech mount script failed:\n{}'.format(traceback.format_exc()))
