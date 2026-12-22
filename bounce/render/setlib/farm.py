"""farm: a sunny farm yard in front of an open stable (saved set; metadata in farm.json).

Actors stand on the dirt yard around the origin. Right behind them (-y) is an open-front horse stable: back wall at
y -14, side walls at x +-8, a sloped roof, hay bales inside (the one at (0, -9.5) is a bed: top z 1.6) and a
"ESTABLO" sign. A big red barn sits back on screen-left, a white farmhouse back on screen-right, white paddock
fences, a water trough, hay bales and round trees all around. Built for "papá salió por leche" (2026-12-20).
"""
import math

import proplib
import sets_school as K
import sets as SS
from sets import Batch, mat, plane, grass_mat, _noise_mat


def _lib(name, x, y, yaw=0.0, scale=1.0, z=0.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def build(rng, lk):
    lawn = grass_mat("farm_lawn")
    plane("farm_lawn", -900, -900, 900, 900, 0.0, lawn)
    dirt = _noise_mat("farm_dirt", "#b88a5a", "#c99d6b", scale=26.0, rough=0.95, speck="#8a6440", bump=0.15)
    G = Batch("farm_ground")
    G.box((0, -2.0, 0.04), (34.0, 22.0, 0.08), dirt)                     # the yard
    G.box((0, 30.0, 0.04), (7.0, 44.0, 0.08), dirt)                      # lane toward the camera side
    G.build()

    red, red2 = mat("barn_red", "#c0392b", 0.75), mat("barn_red2", "#a93226", 0.75)
    white, roof = mat("barn_white", "#f8fafc", 0.6), mat("barn_roof", "#4b5563", 0.7)
    wood, wood2 = mat("stable_wood", "#9a6a3c", 0.85), mat("stable_wood2", "#7c522c", 0.85)
    straw = mat("straw", "#e9c46a", 1.0)

    # ---- the open stable right behind the stage
    S = Batch("stable")
    Y0, W, H = -14.0, 16.0, 9.0
    S.box((0, Y0, H / 2), (W, 0.6, H), wood)                             # back wall
    for k in range(-3, 4):                                               # plank lines
        S.box((k * 2.2, Y0 + 0.32, H / 2), (0.12, 0.05, H), wood2)
    for sx in (-1, 1):
        S.box((sx * W / 2, Y0 + 3.5, H / 2), (0.6, 7.0, H), wood)        # side walls
        S.box((sx * W / 2, Y0 + 7.1, H / 2), (0.9, 0.9, H + 0.2), white)  # white corner posts
        S.box((sx * 4.0, Y0 + 5.2, 1.5), (0.3, 3.6, 3.0), wood2)          # stall dividers
    S.box((0, Y0 + 7.1, H - 0.4), (W + 0.8, 0.9, 0.8), white)            # front beam
    S.box((0, Y0 + 3.5, 0.08), (W, 7.0, 0.1), straw)                     # straw floor
    S.build()
    r = SS.box("stable_roof", (0, Y0 + 3.6, H + 1.2), (W + 2.4, 9.4, 0.6), roof, bevel=0)
    r.rotation_euler[0] = math.radians(-14)
    K.text("ESTABLO", (0, Y0 + 7.62, H - 0.4), 0.75, "#7c2d12")
    _lib("hay_bale", 0.0, -9.5, 0)                                       # the bed (top z 1.6)
    _lib("hay_bale", -5.8, -11.5, 90)
    _lib("hay_bale", 5.8, -11.8, 90)
    _lib("hay_bale", 5.8, -11.8, 90, 1.0, 1.6)

    # ---- big red barn, back left
    B = Batch("barn")
    bx, by, bw, bd, bh = -30.0, -36.0, 22.0, 16.0, 13.0
    B.box((bx, by, bh / 2), (bw, bd, bh), red)
    B.box((bx, by + bd / 2 + 0.1, 5.0), (8.0, 0.3, 10.0), white)          # door frame
    B.box((bx, by + bd / 2 + 0.25, 5.0), (7.2, 0.2, 9.4), red2)
    B.box((bx, by + bd / 2 + 0.1, bh - 1.5), (3.0, 0.3, 2.4), white)       # hayloft window
    B.box((bx, by + bd / 2 + 0.2, bh - 1.5), (2.4, 0.2, 1.8), mat("loft_dark", "#3b1d12", 0.9))
    B.build()
    for s in (-1, 1):
        x_ = SS.box("barn_x", (bx, by + bd / 2 + 0.45, 5.0), (0.5, 0.15, 11.5), white, bevel=0)
        x_.rotation_euler[1] = math.radians(s * 38)
        rf = SS.box("barn_roof", (bx + s * bw / 4.2, by, bh + 2.6), (bw / 2 + 3.0, bd + 1.4, 0.7), roof, bevel=0)
        rf.rotation_euler[1] = math.radians(-s * 32)
    SS.box("barn_gable", (bx, by + bd / 2 - 0.2, bh + 1.6), (bw * 0.62, 0.4, 3.4), red, bevel=0)

    # ---- farmhouse, back right
    Hh = Batch("farmhouse")
    hx, hy = 30.0, -38.0
    Hh.box((hx, hy, 5.0), (20.0, 12.0, 10.0), white)
    Hh.box((hx, hy + 6.1, 3.0), (3.0, 0.3, 6.0), mat("fh_door", "#2563eb", 0.6))
    for x in (-6.0, 6.0):
        Hh.box((hx + x, hy + 6.1, 5.5), (3.4, 0.3, 3.0), mat("fh_win", "#93c5fd", 0.2))
        Hh.box((hx + x, hy + 6.2, 5.5), (0.2, 0.2, 3.0), white)
    Hh.box((hx, hy + 7.5, 0.4), (14.0, 3.0, 0.8), wood)                   # porch
    Hh.build()
    for s in (-1, 1):
        rf = SS.box("fh_roof", (hx, hy + s * 3.4, 12.0), (22.0, 8.0, 0.7), mat("fh_roof", "#b91c1c", 0.7), bevel=0)
        rf.rotation_euler[0] = math.radians(s * 35)

    # ---- white paddock fences, trough, extra hay
    F = Batch("fences")
    for (x0, x1, y) in ((-60.0, -18.0, -18.0), (18.0, 60.0, -18.0)):
        n = int((x1 - x0) / 3.0)
        for k in range(n + 1):
            F.box((x0 + k * 3.0, y, 1.3), (0.35, 0.35, 2.6), white)
        F.box(((x0 + x1) / 2, y, 2.1), (x1 - x0, 0.22, 0.32), white)
        F.box(((x0 + x1) / 2, y, 1.1), (x1 - x0, 0.22, 0.32), white)
    for (x, y0, y1) in ((-22.0, -18.0, 22.0), (22.0, -18.0, 22.0)):
        n = int((y1 - y0) / 3.0)
        for k in range(n + 1):
            F.box((x, y0 + k * 3.0, 1.3), (0.35, 0.35, 2.6), white)
        F.box((x, (y0 + y1) / 2, 2.1), (0.22, y1 - y0, 0.32), white)
        F.box((x, (y0 + y1) / 2, 1.1), (0.22, y1 - y0, 0.32), white)
    F.box((13.0, -8.0, 0.6), (5.0, 1.6, 1.2), mat("trough", "#6b7280", 0.5))      # water trough
    F.box((13.0, -8.0, 1.15), (4.6, 1.2, 0.1), mat("trough_water", "#60a5fa", 0.1))
    F.build()
    for (x, y, yaw) in ((-14.0, -6.0, 20), (-30.0, -12.0, -10), (32.0, -14.0, 15), (-40.0, 6.0, 70)):
        _lib("hay_bale", x, y, yaw)

    # ---- trees all around (clear of the camera lane on +y)
    T = Batch("farm_trees")
    leaf, leaf2 = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8)
    trunk = mat("tree_trunk", "#7a4a2c", 0.9)
    for i in range(80):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(30, 160)
        x, y = math.cos(a) * rr, math.sin(a) * rr
        if y > 0 and abs(x) < 14 + 0.4 * y:
            continue
        if math.hypot(x - bx, y - by) < 18 or math.hypot(x - hx, y - hy) < 16 or abs(y + 18) < 4:
            continue
        K._round_tree(T, x, y, rng.uniform(1.1, 1.9), rng.choice((leaf, leaf2)), trunk, rng)
    T.build()
