# FiTech Cubby Mount — 1987 Chevy V20

A 3D-printed dash mount for a FiTech EFI handheld tuner on a 1987 Chevy V20 (squarebody,
no-A/C dash). It uses the cubby above the climate controls, so no holes are drilled.

Two printed parts:

- **Cubby plug** (`cubby_plug.stl`): a face plate that sits just inside the chrome trim, a front block that fills the
  trim sleeve, and a hollow back section that passes through the inner lip and slopes 10 mm down toward the rear.
- **Handheld cradle** (`handheld_cradle.stl`): an open-top tray for the handheld with a cable slot. It hooks onto the
  plug with two dovetail slide tabs: push in and slide down 20 mm to attach, lift and pull to remove.

## Files

| File | What it is |
|---|---|
| `cubby_plug.stl`, `handheld_cradle.stl` | Print files, already in print orientation |
| `test_plug_front.stl`, `test_lip_ring.stl` | Quick fit-test pieces; print these before the full plug |
| `make_parts.py`, `csg.py` | Python source that generates the STLs (numpy + scipy) |
| `fitech_cubby_mount.scad` | Same model in OpenSCAD |
| `FiTechCubbyMount/` | Fusion script that builds both parts as editable solid bodies |
| `CLAUDE.md` | All measurements and design decisions |
| `old/` | Obsolete first-round test pieces |

## Rebuilding the STLs

```
pip install numpy scipy
python make_parts.py                      # all parts
python make_parts.py cubby_plug           # one part
```

When changing a dimension, update `make_parts.py`, `fitech_cubby_mount.scad` and the Fusion script together.

## Printing

- Material: PETG or ASA. PLA softens in a closed cab in summer.
- Plug: flange face down. Cradle: standing on its bottom wall. Neither needs supports.
- Line the plug with ~1 mm adhesive felt if it rattles.
