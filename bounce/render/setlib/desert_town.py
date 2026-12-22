"""desert_town: a town of adobe houses in a sea of dunes, with no water (saved set; metadata in desert_town.json).

A sandy plaza around the origin; adobe houses (flat roofs, domes, cloth awnings) behind the stage (y -12..-30) and on
both sides (x +-16..), a dry stone cistern at (-9, -7), clay pots, rocks, poles with faded banners. Past the houses
rolling dunes fill every horizon. Keep +y open for the camera. Built for "el pueblo sin agua" (2026-12-21).
"""
import math

import bpy
import sets as S
from sets import Batch, mat, plane, _noise_mat


def _dune(name, x, y, sx, sy, sz, m, rot=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=(x, y, -sz * 0.35))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (sx, sy, sz)
    ob.rotation_euler = (0, 0, math.radians(rot))
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(m)
    return ob


def build(rng, lk):
    sand = _noise_mat("ds_sand", "#e0b072", "#cf9a5c", scale=18.0, rough=0.95, speck="#b98448", bump=0.25)
    plane("ds_ground", -900, -900, 900, 900, 0.0, sand)
    dune = _noise_mat("ds_dune", "#e6b878", "#d29f62", scale=40.0, rough=0.95, bump=0.15)
    for i in range(26):                                           # the sea of dunes, every direction but kept off stage
        a = 2 * math.pi * i / 26 + rng.uniform(-0.1, 0.1)
        r = rng.uniform(140, 230)
        _dune("ds_dune%d" % i, math.cos(a) * r, math.sin(a) * r, rng.uniform(45, 80), rng.uniform(22, 36),
              rng.uniform(14, 30), dune, rot=math.degrees(a) + 90)
    for i in range(10):                                           # nearer, low dunes
        a = 2 * math.pi * i / 10 + 0.3
        r = rng.uniform(100, 120)
        _dune("ds_ldune%d" % i, math.cos(a) * r, math.sin(a) * r, rng.uniform(12, 20), rng.uniform(7, 10),
              rng.uniform(3, 6), dune, rot=math.degrees(a) + 90)
    walls = [mat("ds_adobe%d" % i, c, 0.95) for i, c in enumerate(("#c99e72", "#b98a5e", "#d6b088", "#a87b52"))]
    dark, cloth = mat("ds_door", "#3a2a1e", 0.9), [mat("ds_cloth%d" % i, c, 0.95) for i, c in
                                                     enumerate(("#9b3b2b", "#3f5f7a", "#c9a227", "#7a5c8c"))]
    H = Batch("ds_houses")
    houses = [(-11, -16, 8, 6, 7), (-1, -20, 9, 7, 9), (9, -16, 7, 6, 6.5), (19, -11, 6, 7, 7.5), (-20, -10, 6, 8, 6),
              (-24, 2, 6, 7, 6.5), (24, 3, 7, 6, 8), (2, -32, 12, 8, 11), (-16, -30, 8, 7, 8), (17, -28, 9, 7, 7)]
    for i, (x, y, w, d, h) in enumerate(houses):
        m = walls[i % len(walls)]
        H.box((x, y, h / 2), (w, d, h), m)
        H.box((x, y, h + 0.35), (w + 0.3, d + 0.3, 0.7), walls[(i + 1) % len(walls)])        # parapet
        fy = y + d / 2 + 0.02 if y < -2 else y + (d / 2 + 0.02 if y < 0 else -(d / 2 + 0.02))
        H.box((x - w * 0.15, y + d / 2 + 0.03, 1.7), (1.6, 0.1, 3.4), dark)                  # door
        H.box((x + w * 0.25, y + d / 2 + 0.03, h * 0.62), (1.0, 0.1, 1.0), dark)              # window
        if i % 3 == 0:
            H.box((x - w * 0.15, y + d / 2 + 1.2, 3.9), (3.2, 2.4, 0.08), cloth[i % 4])       # awning
            for sx in (-1.5, 1.5):
                H.box((x - w * 0.15 + sx, y + d / 2 + 2.3, 1.95), (0.15, 0.15, 3.9), mat("ds_pole", "#6b4a2b", 0.9))
        for j in range(3):                                                                    # roof beams
            H.box((x - w / 2 + 1 + j * (w - 2) / 2, y + d / 2 + 0.35, h - 0.8), (0.3, 0.7, 0.3), mat("ds_pole", "#6b4a2b", 0.9))
    H.build()
    for (x, y, r, h) in ((-1, -20, 3.2, 9), (2, -32, 4.0, 11), (19, -11, 2.4, 7.5)):          # domes
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=(x, y, h + 0.7))
        ob = bpy.context.active_object
        ob.scale = (1, 1, 0.8)
        bpy.ops.object.shade_smooth()
        ob.data.materials.append(walls[2])
    C = Batch("ds_props")
    stone = mat("ds_stone", "#9c8a74", 0.9)
    C.cone((-9, -7, 0), 2.4, 2.4, 1.6, stone, sides=16)                                       # the dry cistern
    C.cone((-9, -7, 1.6), 2.6, 2.6, 0.3, mat("ds_stone2", "#8a7862", 0.9), sides=16)
    C.cone((-9, -7, 1.62), 1.8, 1.8, 0.32, mat("ds_hole", "#2a1e15", 0.9), sides=16)
    for (x, y) in ((-10.5, -9.5), (-7.5, -9.6)):
        C.box((x, y, 2.6), (0.3, 0.3, 5.2), mat("ds_pole", "#6b4a2b", 0.9))
    C.box((-9, -9.55, 5.1), (3.4, 0.3, 0.3), mat("ds_pole", "#6b4a2b", 0.9))
    for (x, y, s) in ((6, -9, 1.0), (7.2, -9.6, 0.8), (-14, -4, 1.1), (13, -6, 0.9), (14, -5, 0.7)):   # clay pots
        C.cone((x, y, 0), 0.6 * s, 0.9 * s, 1.0 * s, mat("ds_pot", "#a5532e", 0.8), sides=12)
        C.cone((x, y, 1.0 * s), 0.9 * s, 0.4 * s, 0.6 * s, mat("ds_pot", "#a5532e", 0.8), sides=12)
    for i in range(14):                                                                        # rocks
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(18, 36)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 8:
            continue
        sz = rng.uniform(0.6, 1.6)
        C.box((x, y, sz * 0.35), (sz * 1.6, sz * 1.2, sz * 0.8), stone)
    for (x, y, c) in ((-16, -12, 0), (13, -20, 1), (21, -4, 2)):                               # banners
        C.box((x, y, 4.5), (0.2, 0.2, 9.0), mat("ds_pole", "#6b4a2b", 0.9))
        C.box((x + 1.0, y, 7.8), (2.0, 0.08, 2.6), cloth[c])
    C.build()
