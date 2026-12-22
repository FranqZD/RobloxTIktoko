"""Costume pieces for characters: copy a built character and add simple block gear (no Roblox needed).

    python tools/costume.py scott --like jax --gear visor
    python tools/costume.py doom --like theo --gear mask,hood:#1f6f3a,cape:#1f6f3a,gauntlets,boots,belt --bald --height 1.3
    python tools/costume.py hero_a --like red --gear cape:#2563eb,domino

Gear (each "name" or "name:#colour"):
    visor      a ruby-red visor band over the eyes (the renderer can take it off: plan verb "visor")
    mask       a grey metal face plate with dark eye slits and a mouth grille (hides the face)
    hood       a cloth hood over the head
    cape       a cape from the shoulders down the back
    domino     a small eye mask
    gauntlets  metal forearms and hands
    boots      metal legs (covers the pants)
    belt       a belt with a gold buckle
    collar     a priest's white collar tab
    veil       a white bride's veil (head band + long veil down the back)
--hair-from <name> takes that character's hair/hats instead. --bald drops the copied hair/hat accessories. Writes assets/avatars_classic/<name>/ (the renderer uses it as is).
"""
import argparse
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV = os.path.join(ROOT, "assets", "avatars_classic")
_next_id = [990001000]


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def prism(lo, hi, lo2=None, hi2=None):
    """A box from lo to hi (x, y, z). lo2/hi2 optionally replace the x/z extent of the BOTTOM face (y = lo.y),
    for a flared cape. Returns verts, normals, uvs, faces (flat faces, 4 verts each)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    bx0, bz0 = (lo2 or (x0, None, z0))[0], (lo2 or (x0, None, z0))[2]
    bx1, bz1 = (hi2 or (x1, None, z1))[0], (hi2 or (x1, None, z1))[2]
    c = {  # 8 corners: b = bottom (y0), t = top (y1)
        "b000": (bx0, y0, bz0), "b100": (bx1, y0, bz0), "b101": (bx1, y0, bz1), "b001": (bx0, y0, bz1),
        "t000": (x0, y1, z0), "t100": (x1, y1, z0), "t101": (x1, y1, z1), "t001": (x0, y1, z1)}
    quads = [  # (corners counter-clockwise seen from outside, normal)
        (("b000", "t000", "t100", "b100"), (0, 0, -1)),    # front (-z)
        (("b101", "t101", "t001", "b001"), (0, 0, 1)),     # back
        (("b001", "t001", "t000", "b000"), (-1, 0, 0)),    # left
        (("b100", "t100", "t101", "b101"), (1, 0, 0)),     # right
        (("t000", "t001", "t101", "t100"), (0, 1, 0)),     # top
        (("b000", "b100", "b101", "b001"), (0, -1, 0)),    # bottom
    ]
    V, N, U, F = [], [], [], []
    for q, n in quads:
        i = len(V)
        for k in q:
            V.append(list(c[k]))
            N.append(list(n))
            U.append([0.5, 0.5])
        F += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    return V, N, U, F


def acc(name, part, color, boxes):
    """One accessory (one colour) from several boxes [(lo, hi[, lo2, hi2])]."""
    V, N, U, F = [], [], [], []
    for b in boxes:
        v, n, u, f = prism(*b)
        o = len(V)
        V += v
        N += n
        U += u
        F += [[a + o, b_ + o, c + o] for a, b_, c in f]
    _next_id[0] += 1
    return dict(id=_next_id[0], name="Accessory (%s)" % name, part=part, texture=None, tint=hexrgb(color),
                verts=V, normals=N, uvs=U, faces=F)


METAL, DARK = "#8f99a6", "#16181d"


def gear(kind, color):
    if kind == "visor":
        return [acc("visor lens", "Head", color or "#e3122b", [((-0.63, -0.02, -0.71), (0.63, 0.27, -0.6))]),
                acc("visor frame", "Head", "#2b2f3a", [
                    ((-0.66, 0.27, -0.69), (0.66, 0.35, -0.58)), ((-0.66, -0.1, -0.69), (0.66, -0.02, -0.58)),
                    ((-0.69, -0.1, -0.69), (-0.6, 0.35, 0.2)), ((0.6, -0.1, -0.69), (0.69, 0.35, 0.2)),
                    ((-0.66, 0.02, 0.15), (0.66, 0.2, 0.66))])]
    if kind == "mask":
        return [acc("mask", "Head", color or METAL, [((-0.62, -0.64, -0.7), (0.62, 0.62, -0.58)),
                                                     ((-0.5, 0.3, -0.76), (0.5, 0.4, -0.68))]),   # brow ridge
                acc("mask slits", "Head", DARK, [((-0.46, 0.14, -0.72), (-0.1, 0.24, -0.69)),
                                                 ((0.1, 0.14, -0.72), (0.46, 0.24, -0.69))]
                    + [((-0.3 + i * 0.13, -0.46, -0.72), (-0.23 + i * 0.13, -0.18, -0.69)) for i in range(5)])]
    if kind == "hood":
        c = color or "#1f6f3a"
        return [acc("hood", "Head", c, [((-0.74, 0.6, -0.72), (0.74, 0.8, 0.76)),       # top
                                        ((-0.76, -0.75, -0.72), (-0.62, 0.8, 0.76)),    # sides
                                        ((0.62, -0.75, -0.72), (0.76, 0.8, 0.76)),
                                        ((-0.76, -0.75, 0.62), (0.76, 0.8, 0.78))])]    # back
    if kind == "cape":
        c = color or "#b91c1c"
        return [acc("cape", "Torso", c, [((-1.02, -2.7, 0.52), (1.02, 0.98, 0.62), (-1.35, None, 0.95), (1.35, None, 1.08)),
                                         ((-1.08, 0.92, -0.52), (-0.55, 1.08, 0.62)),   # over the shoulders
                                         ((0.55, 0.92, -0.52), (1.08, 1.08, 0.62))])]
    if kind == "domino":
        return [acc("domino", "Head", color or "#111318", [((-0.5, 0.05, -0.66), (0.5, 0.3, -0.6))])]
    if kind == "gauntlets":
        return [acc("gauntlet " + s, s, color or METAL, [((-0.56, -1.06, -0.56), (0.56, -0.15, 0.56))])
                for s in ("Left Arm", "Right Arm")]
    if kind == "boots":
        return [acc("boot " + s, s, color or "#5b6472", [((-0.53, -1.04, -0.55), (0.53, 1.02, 0.53))])
                for s in ("Left Leg", "Right Leg")]
    if kind == "belt":
        return [acc("belt", "Torso", color or "#3b2a1a", [((-1.03, -0.98, -0.53), (1.03, -0.72, 0.53))]),
                acc("buckle", "Torso", "#e5b53a", [((-0.22, -1.0, -0.58), (0.22, -0.7, -0.52))])]
    if kind == "collar":
        return [acc("collar", "Torso", "#111318", [((-0.62, 0.86, -0.56), (0.62, 1.04, 0.56))]),
                acc("collar tab", "Torso", "#f8fafc", [((-0.16, 0.8, -0.6), (0.16, 1.02, -0.54))])]
    if kind == "veil":
        c = color or "#f8fafc"
        return [acc("veil band", "Head", "#fde68a", [((-0.66, 0.5, -0.66), (0.66, 0.66, 0.66))]),
                acc("veil", "Head", c, [((-0.7, -2.6, 0.6), (0.7, 0.7, 0.7), (-1.15, None, 0.9), (1.15, None, 1.0)),
                                        ((-0.72, -0.4, -0.3), (-0.66, 0.66, 0.66)), ((0.66, -0.4, -0.3), (0.72, 0.66, 0.66))])]
    if kind == "stillsuit":                          # a desert suit that recycles water: shells, tubes, nose plug
        c = color or "#4a3f35"
        return [acc("suit torso", "Torso", c, [((-1.04, -1.04, -0.54), (1.04, 1.04, 0.54))]),
                acc("suit tubes", "Torso", "#1f1a15", [((-0.75, -0.9, -0.6), (-0.6, 0.95, -0.54)),
                                                       ((0.6, -0.9, -0.6), (0.75, 0.95, -0.54)),
                                                       ((-1.06, -0.7, -0.58), (1.06, -0.52, 0.58)),
                                                       ((-0.3, 0.2, -0.62), (0.3, 0.6, -0.54))]),
                acc("suit pads", "Torso", "#8b7355", [((-0.9, 0.6, -0.6), (-0.4, 0.95, -0.55)),
                                                      ((0.4, 0.6, -0.6), (0.9, 0.95, -0.55))])] + \
               [acc("suit " + s_, s_, c, [((-0.53, -1.03, -0.53), (0.53, 1.03, 0.53))])
                for s_ in ("Left Arm", "Right Arm", "Left Leg", "Right Leg")] + \
               [acc("suit boots", s_, "#2b241d", [((-0.55, -1.05, -0.56), (0.55, -0.55, 0.56))]) for s_ in ("Left Leg", "Right Leg")] + \
               [acc("nose plug", "Head", "#1f1a15", [((-0.1, -0.12, -0.7), (0.1, 0.0, -0.6)),
                                                     ((0.1, -0.12, -0.66), (0.62, -0.02, -0.58))])]
    raise SystemExit("unknown gear: " + kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--like", required=True)
    ap.add_argument("--gear", default="")
    ap.add_argument("--bald", action="store_true")
    ap.add_argument("--hair-from")
    ap.add_argument("--height", type=float)
    a = ap.parse_args()
    src, dst = os.path.join(AV, a.like), os.path.join(AV, a.name)
    if os.path.abspath(src) == os.path.abspath(dst):
        raise SystemExit("pick a new name")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    d = json.load(open(os.path.join(dst, "avatar.json")))
    d["name"] = a.name
    if a.bald:
        d["accessories"] = []
    if a.hair_from:                                   # hair/hats from another built character
        other = os.path.join(AV, a.hair_from)
        od = json.load(open(os.path.join(other, "avatar.json")))
        d["accessories"] = od["accessories"]
        for x in od["accessories"]:
            if x.get("texture"):
                shutil.copy(os.path.join(other, x["texture"]), os.path.join(dst, x["texture"]))
    if a.height:
        d["height"] = a.height
    for g in filter(None, a.gear.split(",")):
        kind, _, color = g.partition(":")
        d["accessories"] += gear(kind.strip(), color.strip() or None)
        if kind.strip() == "mask":                     # nothing of the face or skin peeks out under the plate
            d["parts"]["Head"]["color"] = hexrgb("#5b6472")
    json.dump(d, open(os.path.join(dst, "avatar.json"), "w"))
    print("made", dst, "with", len(d["accessories"]), "accessories")


if __name__ == "__main__":
    main()
