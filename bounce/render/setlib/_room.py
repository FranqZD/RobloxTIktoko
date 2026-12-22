"""Shared shell for small indoor saved sets (living_room, classroom, store): floor, 4 cutaway walls, ceiling, light."""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat


def lib(name, x, y, yaw=0.0, scale=1.0, z=0.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def room(tag, X0, X1, Y0, Y1, H, floor_cols, wall_col, low_col, decor=None, light=650.0):
    """decor: {"back"|"left"|"right"|"front": fn(B)} adds boxes to that wall's batch (cut away with it)."""
    try:
        floor = _noise_mat(tag + "_floor", floor_cols[0], floor_cols[1], scale=8.0, rough=0.5, bump=0.05)
    except Exception:
        floor = mat(tag + "_floor", floor_cols[0], 0.5)
    plane(tag + "_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)
    wall, low = mat(tag + "_wall", wall_col, 0.8), mat(tag + "_low", low_col, 0.6)
    decor = decor or {}

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(tag + "_" + name)
        cx, cy = center
        B.box((cx, cy, 1.6), (size[0], size[1], 3.2), low)
        B.box((cx, cy, 3.2 + (H - 3.2) / 2), (size[0], size[1], H - 3.2), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    wall_group("back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), decor.get("back"))
    wall_group("front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0), decor.get("front"))
    wall_group("left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), decor.get("left"))
    wall_group("right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), decor.get("right"))
    C = Batch(tag + "_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat(tag + "_ceiling", "#f1f0ec", 0.8))
    C.box((0, -2.0, H - 0.15), (6.0, 2.0, 0.2), emit_mat(tag + "_panel", "#fffaf0", 1.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -1.0, H - 0.4), (9.0, 9.0), light, "#fff6ea", shadow=True, square=True)
    S.point((0, 5.0, 7.0), "#ffffff", 120.0, 1.0)
    return dict(mat=mat, emit_mat=emit_mat)
