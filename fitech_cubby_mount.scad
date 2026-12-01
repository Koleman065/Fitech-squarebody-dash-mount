// FiTech handheld mount for the dash cubby of a 1987 Chevy V20 (no-A/C dash)
// Two printed parts that hook together with two dovetail slide tabs, no hardware:
//   plug   - flange over the chrome trim, a front block that fills the trim sleeve,
//            and a tapered hollow section that passes through the lip into the pocket
//   cradle - open-top tray for the handheld; two dovetail tabs on its back
// To attach: push the tabs into the wide pockets in the plug face, slide down.
// To remove: lift the cradle about 20 mm and pull it toward you.
// All dimensions in millimetres. Open in OpenSCAD, pick a part, F6, export STL.
// Print the plug flange-down. Print the cradle standing on its bottom wall.
//
// Plug modelling coordinates: +x = to YOUR RIGHT as you face the dash, +y up,
// +z = depth into the dash from the bezel face, origin at the centre of the lip opening.

/* [What to render] */
part = "assembly"; // [assembly, plug, cradle, test_plug_front, test_lip_ring]

/* [Cubby, as measured] */
chrome_w_top    = 150;    // chrome opening width at the top
chrome_w_bot    = 159.5;  // chrome opening width at the bottom (right side slants out)
chrome_h        = 75;     // chrome opening height
// Chrome opening's left edge is this far left of the lip's left edge (from the photo)
chrome_left_off = 8;
lip_w           = 125;    // lip opening width
lip_h           = 55;     // lip opening height
lip_step        = 2;      // ledge on top, bottom and left
lip_depth_tr    = 35;     // bezel face to lip, top right
lip_depth_br    = 20;     // bezel face to lip, bottom right
lip_depth_min   = 20;
lip_depth_max   = 35;
// Lip's right side leans: its top is this much further left than its bottom
lip_skew        = 3;

/* [Plug] */
// Gap per side between plug and cubby; fill it with ~1 mm adhesive felt
clearance   = 1.0;
// Depth the plug reaches (the back wall is 105+ mm in)
plug_end    = 80;
// Degrees per side the plug narrows behind the lip
draft       = 1.5;
// Back section slopes down from the inner lip: floor at the rear is this far below the floor at the lip
slope_start     = 24;   // deepest point of the lip along the floor (bottom left)
floor_drop_rear = 10;
wall        = 3;
face_t      = 5;     // solid thickness behind the face for the tab pockets
flange_t    = 3;
flange_lip  = 2;     // flange overlap around the chrome opening
flange_r    = 1.5;
corner_r    = 1;
// Flange edge trims from the front test fit (+ grows, - shrinks)
flange_left_adj = -4;
// sized to sit just inside the chrome: 148 top, 154 bottom, 73 tall
flange_top_adj  = -0.5;
flange_right_top_adj = -2;
flange_right_bot_adj = -5.5;
// Back section's right side pulled in further, from the second lip-ring fit
back_right_trim_top = 5;
back_right_trim_bot = 5;
flange_bot_adj  = -5.5;

/* [Slide tabs] */
tab_x       = 45;
tab_len     = 20;
tab_root    = 8;
tab_depth   = 4;
slide_fit   = 0.25;
// Cradle centre relative to the lip centre; 5 mm right centres it on the chrome
mount_dx    = 5;
mount_dy    = 0;

/* [Handheld, as measured] */
hh_w        = 152;
hh_h        = 66.5;
hh_t        = 14.75;
fit         = 0.5;
hold_h      = 55;

/* [Cradle] */
plate_t     = 3;
rail        = 3;
lip         = 3;     // side lips wrap this far over the front of the handheld
lip_bottom  = 2;     // bottom lip (screen is close to this edge)
lip_t       = 1.5;   // how far the lips stand proud of the handheld's face
cable_w     = 13;    // slot in the bottom for the 9 mm cable
// Slot centre, measured from the handheld's right edge as you face the screen
cable_from_right = 44;

$fn = 48;

// ---------- derived ----------
function lerp(a, b, f) = a + (b - a) * f;
chrome_lx = -lip_w / 2 - chrome_left_off;
chrome_rt = chrome_lx + chrome_w_top;
chrome_rb = chrome_lx + chrome_w_bot;
// right wall of the chrome funnel, assumed straight from the face to the lip
function funnel_rt(z) = lerp(chrome_rt, lip_w / 2 - lip_skew, min(z / lip_depth_tr, 1));
function funnel_rb(z) = lerp(chrome_rb, lip_w / 2, min(z / lip_depth_br, 1));
stageA_len = lip_depth_min - 4;
function shrink(z) = max(0, z - lip_depth_max) * tan(draft);
// centre-line drop; includes the draft so the FLOOR ends exactly floor_drop_rear lower at plug_end
function drop(z) = max(0, z - slope_start) * (floor_drop_rear + shrink(plug_end)) / (plug_end - slope_start);

slot_len  = 2 * tab_len + 0.5;
slot_root = tab_root + 2 * slide_fit;
slot_d    = tab_depth + 0.3;

cr_w    = hh_w + 2 * (fit + rail);
cr_h    = hold_h + rail;
cr_top  = plate_t + hh_t + fit + lip_t;
cable_x = hh_w / 2 - cable_from_right;
cr_my   = cr_h / 2;

// ---------- helpers ----------
// rounded quadrilateral with a vertical left side and a possibly slanted right side
module quad(lx, rt, rb, yt, yb, r) {
    offset(r = r) offset(delta = -r) polygon([[lx, yb], [rb, yb], [rt, yt], [lx, yt]]);
}

module at(z) { translate([0, 0, z]) linear_extrude(0.01) children(); }

module B_prof(z, inset) {
    t = shrink(z) + clearance + inset;
    quad(-lip_w / 2 + t,
         lip_w / 2 - t - back_right_trim_bot
             - (lip_skew + back_right_trim_top - back_right_trim_bot) * (lip_h / 2 - t) / (lip_h / 2),
         lip_w / 2 - t - back_right_trim_bot,
         lip_h / 2 - t - drop(z), -lip_h / 2 + t - drop(z),
         max(corner_r - inset, 0.5));
}

module stageB(z0, z1, inset = 0) {
    // one straight loft per segment between the bends (slope start, end of the lip)
    zs = concat([z0], [for (b = [slope_start, lip_depth_max]) if (b > z0 && b < z1) b], [z1]);
    for (k = [0 : len(zs) - 2])
        hull() {
            at(zs[k]) B_prof(zs[k], inset);
            at(zs[k + 1] - 0.01) B_prof(zs[k + 1], inset);
        }
}

module stageA(z0, z1, inset = 0) {
    c = clearance + inset;
    yt = lip_h / 2 + lip_step - c;
    translate([0, 0, z0]) linear_extrude(z1 - z0)
        quad(-lip_w / 2 - lip_step + c, funnel_rt(stageA_len) - c, funnel_rb(stageA_len) - c,
             yt, -yt, max(corner_r - inset, 0.5));
}

module flange() {
    o = flange_lip;
    translate([0, 0, -flange_t]) linear_extrude(flange_t)
        quad(chrome_lx - o - flange_left_adj, chrome_rt + o + flange_right_top_adj, chrome_rb + o + flange_right_bot_adj,
             chrome_h / 2 + o + flange_top_adj, -chrome_h / 2 - o - flange_bot_adj, flange_r);
}

// dovetail prism running along +y from y = 0, flaring toward `dir` in z (+1 or -1)
module dovetail(root, depth, len, dir) {
    rotate([-90, 0, 0]) linear_extrude(len)
        polygon([[-root / 2, 0], [root / 2, 0],
                 [root / 2 + depth, -dir * depth], [-root / 2 - depth, -dir * depth]]);
}

module tab_pockets() {
    for (sx = [-1, 1])
        translate([mount_dx + sx * tab_x, mount_dy - slot_len / 2, -flange_t]) {
            translate([0, 0, -0.01]) dovetail(slot_root, slot_d + 0.01, tab_len + 0.2, 1);
            translate([-slot_root / 2 - slot_d, tab_len, -0.01])
                cube([slot_root + 2 * slot_d, slot_len - tab_len, slot_d + 0.01]);
        }
}

// modelled in "your right = +x" coordinates; the mirror makes it a normal right-handed part
module plug() {
    mirror([1, 0, 0]) difference() {
        union() { flange(); stageA(-1.5, stageA_len); stageB(-1, plug_end); }
        stageB(face_t, plug_end + 1, wall);
        tab_pockets();
    }
}

module test_plug_front() {
    mirror([1, 0, 0]) difference() {
        union() { flange(); stageA(-1.5, stageA_len); stageB(-1, 30); }
        stageA(-4, stageA_len - 2, 2);
        stageB(-4, 31, 2);
    }
}

module test_lip_ring() {
    linear_extrude(3) difference() { B_prof(0, 0); B_prof(0, 5); }
}

// ---------- cradle: x = width, y = up the handheld, z = toward you, back at z = 0 ----------
module cradle() {
    difference() {
        union() {
            translate([-cr_w / 2, 0, 0]) cube([cr_w, cr_h, plate_t]);
            translate([-cr_w / 2, 0, 0]) cube([cr_w, rail, cr_top]);
            translate([-cr_w / 2, 0, cr_top - lip_t]) cube([cr_w, rail + lip_bottom, lip_t]);
            for (s = [-1, 1]) scale([s, 1, 1]) {
                translate([cr_w / 2 - rail, 0, 0]) cube([rail, cr_h, cr_top]);
                translate([cr_w / 2 - rail - lip, 0, cr_top - lip_t])
                    cube([rail + lip, cr_h, lip_t]);
            }
            // slide tabs; the 45-degree ramp at the bottom lets it print standing up
            for (sx = [-1, 1])
                translate([sx * tab_x, cr_my - slot_len / 2, 0]) hull() {
                    translate([0, tab_depth, 0])
                        dovetail(tab_root, tab_depth, tab_len - tab_depth, -1);
                    translate([-tab_root / 2, 0, -0.01]) cube([tab_root, 0.01, 0.01]);
                }
        }
        translate([cable_x - cable_w / 2, -1, plate_t])
            cube([cable_w, rail + lip + 2, cr_top]);
    }
}

// ---------- output ----------
if (part == "plug") plug();
else if (part == "cradle") cradle();
else if (part == "test_plug_front") test_plug_front();
else if (part == "test_lip_ring") test_lip_ring();
else {
    plug();
    color("orange") translate([-mount_dx, mount_dy - cr_my, -flange_t])
        rotate([0, 180, 0]) cradle();
}
