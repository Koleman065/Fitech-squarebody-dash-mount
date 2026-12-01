# FiTech Cubby Mount (1987 Chevy V20)

3D-printed dash mount for a FiTech EFI handheld. A **plug** fills the cubby above the
climate control (truck has no A/C); a removable **cradle** holds the handheld and hooks
onto the plug with two dovetail slide tabs (push in, slide down 20 mm; lift and pull to remove).

## Files
- `make_parts.py` + `csg.py` — source of truth. Builds STLs with numpy/scipy:
  `python make_parts.py [cubby_plug handheld_cradle test_plug_front test_lip_ring]`
- `fitech_cubby_mount.scad` — same model in OpenSCAD (kept in sync by hand; never rendered).
- `FiTechCubbyMount/` — Fusion script that builds both parts as B-rep bodies (untested in Fusion).
- `*.stl` — current print files, already in print orientation.
- `old/` — obsolete first-round test pieces; ignore.

When changing a dimension, update **all three**: `make_parts.py`, the `.scad`, and the Fusion script.

## Coordinates
Plug: xr = to the driver's right facing the dash, y up, z = depth into the dash from the
bezel face (z = 0), origin at the centre of the lip opening. Meshes/Fusion use X = -xr so the
part is not mirrored. In a slicer (plug flange-down) the slanted right side appears on the left.

## Cubby (measured)
- Chrome trim opening at bezel face: 150 wide at top, 159.5 at bottom (only the RIGHT side
  slants; left side is vertical), 75 tall.
- Inner lip opening: 125 x 55, 2 mm ledge on top/bottom/left. Right side of lip leans: top is
  ~3 mm further left than bottom (`lip_skew`).
- Bezel face to lip: 31 TL, 24 BL, 20 BR, 35 TR. Lip to back wall: 81.5-89 mm.
- Pocket size behind the lip not measured, so the back section has 1.5 deg/side draft.

## Plug
- Flange sits just INSIDE the chrome opening (no overlap): 148 wide at top, 154 at bottom,
  73 tall, 3 thick, left side vertical (`flange_*_adj`).
- Front block fills chrome sleeve to 16 mm deep. Back section 1 mm clearance in the lip, with
  its right side pulled in a further 5 mm at top / 5 mm at bottom (`back_right_trim_*`),
  reaches 80 mm deep, hollow with 3 mm walls. Behind the inner lip (from 24 mm deep) it slopes
  down so its floor at the rear is 10 mm below the floor at the lip (`floor_drop_rear`). Corner radius 1 mm (user wants square corners).
- Cradle offset `mount_dx = 5` mm right of lip centre (centres it on the chrome).

## Handheld / cradle
- Handheld 152 W x 66.5 H x 14.75 T. Screen 100 x 58, starts 15 mm from left, 4 mm from bottom;
  D-pad on right starts 5 mm from the right edge.
- Cable exits the bottom, near edge 39.5 mm from the right edge, 9 mm wide at its base.
  Cable slot 13 mm wide, spanning 37.5-50.5 mm from the handheld's right edge.
- Lips: sides 3 mm, bottom 2 mm, standing 1.5 mm proud. Rails cover bottom 55 mm of height.
- Dovetail tabs: 8 mm root, 4 mm deep, 20 mm long, at +/-45 mm; 0.25 mm slide fit per side.

## Status
Waiting on test fits of `test_lip_ring.stl` and `test_plug_front.stl` before printing the
full plug. Print in PETG or ASA (not PLA).

## Fusion MCP
`.mcp.json` points Claude Code at Fusion's local MCP server (http://127.0.0.1:27182/mcp).
Enable it in Fusion: Preferences > General > API > Fusion MCP server. Start Fusion first.
