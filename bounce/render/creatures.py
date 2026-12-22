"""Bug creatures for the cooties story (2026-11-19): chunky Roblox-style bugs built from bevelled parts.

Styles (all face +y at yaw 0, base at z = 0, kid-sized so `scale` sets the size the same way turkeys do):
  beetle      a kid turned into a beetle: green shell, big cartoon eyes      ("beetle:#ef4444" adds a cap in that colour)
  ladybug     red shell with black dots                                       ("ladybug:sash" adds the mayor's sash)
  firefly     dark body, glowing yellow tail, flapping wings (fly it with "z")
  cootie      the small cootie bug that spreads it (green, big eyes); scale 0.3-0.5 for swarms
  queen       the Cootie Queen: crowned, angry face, purple-spotted, big wings; use scale 3.5-4.5
  dog         a friendly brown dog with floppy ears and a red collar (scale 0.8)
  gatekeeper  the maze's stone giant ("gatekeeper[:reach|:wide][:red]"); use scale 3.5-4.5
  horse       a blocky horse, ~6.3 tall ("horse:tie" = dad's tie; "horse:3:#coat:#saddle" = race number + colours)
  raccoons    the doctor who is clearly three raccoons in a lab coat (~7 tall)
  hen         a plump white hen ("hen:bow" = mom's pink bow)
  worm        a giant sand worm rising out of the ground, toothed round mouth (scale 2.5-4; z_keys to rise/sink)

Wing pivots are empties named "bugwing_L/R"; sets.prop() keyframes their flap along the prop's path.
Used through the turkey/creature system: plan beat "turkeys": [{"id": "q", "style": "queen", "scale": 4, ...}].
"""
import math

import proplib

STYLES = ("beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper", "horse", "raccoons", "hen", "worm")


def _eyes(k, x0, y, z, r=0.32, angry=False):
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), "#ffffff", scale=(1, 0.55, 1.15), rough=0.3)
        k.sphere(r * 0.48, (sx * x0 * 0.92, y + r * 0.42, z - r * 0.15), "#111111", scale=(1, 0.5, 1), rough=0.2)
        k.sphere(r * 0.14, (sx * x0 * 0.86, y + r * 0.62, z), "#ffffff", rough=0.2)           # catch-light
        if angry:
            k.box((r * 2.2, 0.18, 0.2), (sx * x0, y + 0.05, z + r * 1.25), "#111111", rot=(0, sx * 22, 0), bevel=0.05)


def _legs(k, color, n=3, half_w=1.1, ys=(0.9, 0.0, -0.9), z=0.75, thick=0.22, reach=0.9):
    for sx in (-1, 1):
        for y in ys[:n]:
            k.box((reach, thick, thick), (sx * (half_w + reach / 2 - 0.1), y, z), color, rot=(0, sx * -20, 0), bevel=0.06)
            k.box((thick, thick, z + 0.1), (sx * (half_w + reach - 0.15), y, (z + 0.1) / 2), color, bevel=0.06)


def _antennae(k, x0, y, z, color, tip, length=1.1):
    for sx in (-1, 1):
        k.box((0.1, 0.1, length), (sx * x0, y + 0.25, z + length / 2), color, rot=(-25, sx * 20, 0), bevel=0.03)
        k.sphere(0.16, (sx * (x0 + 0.2), y + 0.55, z + length * 0.95), tip)


def _wings(k, x0, y, z, L, W, color="#dff6ff", emit=0.35, tilt=20):
    """Two wing pivots (bugwing_L / bugwing_R) at the back; each holds a translucent-looking pane + a vein."""
    import bpy
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * x0, y, z)
        piv["side"] = sx
        w = k.sphere(1.0, (0, 0, 0), color, scale=(L / 2, W / 2, 0.05), emit=emit, rough=0.2)   # oval wing
        v = k.box((L * 0.85, 0.08, 0.07), (0, 0, 0), "#7dd3fc", bevel=0.02)                     # vein
        for o in (w, v):
            o.parent = piv
            o.location = (sx * L / 2, -W * 0.3, 0.0 if o is w else 0.05)
            o.rotation_euler = (0, 0, math.radians(sx * -tilt))


def beetle(k, cap=None, shell="#2fa84f", dots=None):
    dark = "#14532d" if not dots else "#111111"
    k.box((2.3, 3.0, 0.6), (0, -0.1, 0.75), "#1f2937", bevel=0.2)                          # belly
    k.sphere(1.45, (0, -0.25, 1.35), shell, scale=(0.95, 1.2, 0.62), rough=0.25)           # shell
    k.box((0.09, 3.2, 0.12), (0, -0.25, 2.25), dark, rot=(0, 0, 0), bevel=0.02)             # wing-case split
    if dots:
        for (x, y) in ((-0.7, 0.4), (0.7, 0.4), (-0.85, -0.7), (0.85, -0.7), (-0.4, -1.5), (0.4, -1.5), (0, 0.9)):
            k.sphere(0.28, (x, y - 0.25, 2.0 - 0.15 * abs(x)), "#111111", scale=(1, 1, 0.45), rough=0.3)
    k.box((1.5, 1.2, 1.15), (0, 1.7, 1.3), "#1f2937", bevel=0.3)                            # head
    _eyes(k, 0.42, 2.25, 1.55, r=0.3)
    k.box((0.5, 0.1, 0.12), (0, 2.32, 0.95), "#111111", bevel=0.03)                         # mouth
    _antennae(k, 0.35, 1.9, 1.85, "#111111", "#111111")
    _legs(k, "#111111", half_w=1.0, ys=(0.8, -0.1, -1.0), z=0.7)
    if cap:                                                                                 # the kid's cap
        k.box((1.3, 1.2, 0.45), (0, 1.65, 2.05), cap, bevel=0.15)
        k.box((1.2, 0.8, 0.12), (0, 2.4, 1.86), cap, bevel=0.04)


def ladybug(k, sash=False):
    beetle(k, shell="#e11d2e", dots=True)
    if sash:
        k.box((0.35, 0.12, 2.6), (0, 0.5, 1.75), "#facc15", rot=(55, 0, 90), bevel=0.04)


def firefly(k):
    k.box((1.3, 1.4, 1.1), (0, 0.4, 1.5), "#3f2a1d", bevel=0.3)                             # thorax
    k.box((1.15, 1.8, 1.0), (0, -1.1, 1.35), "#fde047", emit=3.0, bevel=0.35)               # glowing tail
    k.box((1.1, 1.0, 1.0), (0, 1.5, 1.6), "#1f2937", bevel=0.3)                             # head
    k.box((1.25, 0.5, 0.25), (0, 1.3, 2.15), "#ef4444", bevel=0.08)                         # red head shield
    _eyes(k, 0.32, 2.0, 1.65, r=0.26)
    _antennae(k, 0.25, 1.6, 2.0, "#111111", "#111111", length=1.0)
    _legs(k, "#111111", half_w=0.6, ys=(0.7, 0.2, -0.3), z=0.85, thick=0.16, reach=0.6)
    _wings(k, 0.35, 0.2, 2.1, 2.3, 1.3)


def cootie(k):
    k.sphere(1.0, (0, -0.1, 1.15), "#5fd13f", scale=(1.0, 1.2, 0.85), rough=0.4)            # round body
    for (x, y, z) in ((-0.55, -0.6, 1.7), (0.6, -0.2, 1.8), (0.0, -1.1, 1.3), (0.7, -0.9, 1.1)):
        k.sphere(0.22, (x, y, z), "#3c9a2a", scale=(1, 1, 0.5), rough=0.4)
    k.sphere(0.75, (0, 1.05, 1.4), "#7ee05a", rough=0.4)                                     # head
    _eyes(k, 0.3, 1.62, 1.55, r=0.3)
    k.box((0.45, 0.1, 0.1), (0, 1.78, 1.05), "#14532d", bevel=0.03)
    _antennae(k, 0.3, 1.05, 2.0, "#14532d", "#a3e635", length=0.9)
    _legs(k, "#14532d", half_w=0.85, ys=(0.6, -0.1, -0.8), z=0.6, thick=0.17, reach=0.7)


def queen(k):
    body, spot, dark = "#4fbf35", "#7c3aed", "#14532d"
    k.sphere(1.3, (0, -1.4, 1.5), body, scale=(1.0, 1.35, 0.8), rough=0.35)                 # abdomen
    k.box((2.1, 1.6, 1.6), (0, 0.4, 1.7), body, bevel=0.4)                                   # thorax
    for (x, y, z) in ((-0.7, -1.2, 2.3), (0.75, -1.8, 2.1), (0.1, -2.5, 1.8), (-0.9, -2.2, 1.3), (0.9, -0.7, 2.2)):
        k.sphere(0.3, (x, y, z), spot, scale=(1, 1, 0.5), rough=0.3)
    k.box((2.0, 1.7, 1.7), (0, 1.75, 2.35), "#5fd13f", bevel=0.45)                           # big head
    _eyes(k, 0.48, 2.6, 2.55, r=0.38, angry=True)
    k.box((1.0, 0.12, 0.2), (0, 2.66, 1.85), "#111111", bevel=0.04)                          # frown
    for sx in (-1, 1):                                                                       # mandibles
        k.box((0.25, 0.8, 0.25), (sx * 0.45, 2.75, 1.55), dark, rot=(0, 0, sx * 25), bevel=0.08)
    gold = "#facc15"
    k.box((1.5, 1.2, 0.3), (0, 1.75, 3.35), gold, bevel=0.08)                                # crown band
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        k.cyl(0.22, 0.6, (x, 1.75 + (0.35 if i == 1 else 0.0), 3.75), gold, r2=0.02, sides=4, bevel=0.0)
        k.sphere(0.1, (x, 2.3, 3.4), ("#ef4444", "#3b82f6", "#ef4444")[i])
    _antennae(k, 0.55, 1.75, 3.3, dark, "#a3e635", length=1.3)
    _legs(k, dark, half_w=1.0, ys=(0.9, 0.0, -0.9), z=1.0, thick=0.3, reach=1.2)
    _wings(k, 0.6, -0.2, 2.6, 3.2, 1.8, color="#e9d5ff", emit=0.4, tilt=25)


def dog(k, coat="#c58a50"):
    k.box((1.3, 2.6, 1.2), (0, 0, 1.55), coat, bevel=0.3)                                  # body
    k.box((1.15, 1.1, 1.05), (0, 1.55, 2.35), coat, bevel=0.3)                             # head
    k.box((0.7, 0.7, 0.5), (0, 2.25, 2.15), "#e8c79c", bevel=0.18)                         # snout
    k.sphere(0.16, (0, 2.62, 2.3), "#111111", rough=0.3)                                   # nose
    k.box((0.4, 0.04, 0.12), (0, 2.6, 1.98), "#7f1d1d", bevel=0.03)                        # mouth
    k.box((0.3, 0.15, 0.32), (0, 2.5, 1.8), "#f472b6", bevel=0.08)                         # tongue
    for sx in (-1, 1):
        k.sphere(0.13, (sx * 0.3, 2.1, 2.6), "#111111", rough=0.2)                         # eyes
        k.sphere(0.04, (sx * 0.27, 2.21, 2.65), "#ffffff", rough=0.2)
        k.box((0.3, 0.45, 0.7), (sx * 0.62, 1.4, 2.5), "#7c4a24", rot=(0, sx * -15, 0), bevel=0.1)   # floppy ears
        for y in (0.9, -0.9):
            k.box((0.38, 0.38, 1.0), (sx * 0.4, y, 0.5), coat, bevel=0.1)                  # legs
            k.box((0.42, 0.5, 0.18), (sx * 0.4, y + 0.08, 0.09), "#e8c79c", bevel=0.06)    # paws
    k.box((0.22, 0.9, 0.22), (0, -1.6, 2.2), coat, rot=(-40, 0, 0), bevel=0.08)            # tail
    k.box((1.2, 0.2, 0.25), (0, 1.0, 2.0), "#ef4444", bevel=0.06)                          # collar


def horse(k, coat="#8b5a2b", tie=False, number=None, saddle="#dc2626"):
    """A blocky race horse, about 6.3 tall (head) at scale 1, facing +y. tie: dad's blue tie on its chest (dad as a
    horse). number: a racing saddle cloth with that number (other horses in the race)."""
    dark, mane = "#2b1a10", "#3b2414"
    k.box((1.7, 4.2, 1.8), (0, 0, 3.1), coat, bevel=0.35)                                  # body
    for sx in (-1, 1):
        for y in (1.5, -1.5):
            k.box((0.55, 0.6, 2.4), (sx * 0.55, y, 1.25), coat, bevel=0.15)              # legs
            k.box((0.62, 0.7, 0.35), (sx * 0.55, y + 0.05, 0.18), dark, bevel=0.08)       # hooves
    k.box((1.0, 1.2, 2.8), (0, 2.05, 4.55), coat, rot=(-42, 0, 0), bevel=0.25)              # neck
    k.box((0.32, 0.6, 2.9), (0, 1.62, 4.95), mane, rot=(-42, 0, 0), bevel=0.1)             # mane
    k.box((1.0, 2.1, 1.05), (0, 3.45, 5.55), coat, rot=(-32, 0, 0), bevel=0.25)            # head (nose down)
    k.box((0.98, 0.8, 0.9), (0, 4.25, 5.0), "#d6b58c", rot=(-32, 0, 0), bevel=0.2)         # muzzle
    for sx in (-1, 1):
        k.sphere(0.08, (sx * 0.22, 4.6, 4.95), "#111111", rough=0.3)                      # nostrils
        k.sphere(0.21, (sx * 0.5, 3.15, 6.0), "#ffffff", rough=0.3)                         # eyes (big, cartoon)
        k.sphere(0.11, (sx * 0.6, 3.27, 6.02), "#111111", rough=0.2)
        k.box((0.25, 0.25, 0.6), (sx * 0.3, 2.75, 6.55), coat, rot=(-10, sx * 12, 0), bevel=0.08)   # ears
    k.box((0.36, 0.36, 1.9), (0, -2.35, 2.9), mane, rot=(28, 0, 0), bevel=0.12)            # tail
    k.box((0.5, 0.06, 0.12), (0, 4.5, 4.62), "#7f1d1d", rot=(-32, 0, 0), bevel=0.02)       # mouth
    if tie:
        k.box((1.15, 0.3, 0.3), (0, 2.55, 3.85), "#f8fafc", rot=(-32, 0, 0), bevel=0.08)    # shirt collar
        k.box((0.42, 0.18, 0.38), (0, 2.78, 3.6), "#1d4ed8", bevel=0.06)                   # knot
        k.box((0.45, 0.14, 1.4), (0, 2.75, 2.8), "#1d4ed8", rot=(-8, 0, 0), bevel=0.06)    # tie
    if number is not None:
        for sx in (-1, 1):
            k.box((0.1, 1.8, 1.2), (sx * 0.9, 0.1, 3.3), saddle, bevel=0.03)                # saddle cloth
            k.box((0.06, 0.8, 0.8), (sx * 0.96, 0.1, 3.3), "#ffffff", bevel=0.02)
        k.box((1.8, 1.8, 0.2), (0, 0.1, 4.05), saddle, bevel=0.06)


def raccoons(k):
    """The doctor: obviously three raccoons stacked inside one white lab coat, about 7 tall. One head on top, one
    peeking out between the buttons, one peeking out under the hem; a striped tail hangs out the back."""
    fur, mask, light = "#8d8f94", "#25262b", "#e5e7eb"
    coat = "#f8fafc"

    def head(x, y, z, s=1.0, turn=0):
        k.box((1.3 * s, 1.1 * s, 1.0 * s), (x, y, z), fur, rot=(0, 0, turn), bevel=0.3 * s)
        k.box((1.34 * s, 0.4 * s, 0.34 * s), (x, y + 0.42 * s, z + 0.08 * s), mask, rot=(0, 0, turn), bevel=0.1 * s)
        k.box((0.6 * s, 0.5 * s, 0.4 * s), (x, y + 0.62 * s, z - 0.22 * s), light, rot=(0, 0, turn), bevel=0.14 * s)
        k.sphere(0.1 * s, (x, y + 0.88 * s, z - 0.15 * s), "#111111", rough=0.3)                       # nose
        for sx in (-1, 1):
            k.sphere(0.13 * s, (x + sx * 0.3 * s, y + 0.6 * s, z + 0.1 * s), "#ffffff", rough=0.2)      # eyes
            k.sphere(0.07 * s, (x + sx * 0.3 * s, y + 0.7 * s, z + 0.1 * s), "#111111", rough=0.2)
            k.box((0.34 * s, 0.2 * s, 0.4 * s), (x + sx * 0.45 * s, y, z + 0.6 * s), fur, bevel=0.08 * s)  # ears
            k.box((0.18 * s, 0.1 * s, 0.22 * s), (x + sx * 0.45 * s, y + 0.06 * s, z + 0.6 * s), mask, bevel=0.03 * s)
    k.box((2.2, 1.5, 4.7), (0, 0, 2.95), coat, rough=0.8, bevel=0.25)                       # the coat
    k.box((2.24, 0.06, 0.06), (0, 0.76, 0.62), "#cbd5e1", bevel=0.0)                         # hem line
    for sx in (-1, 1):
        k.box((0.6, 0.7, 3.0), (sx * 1.35, 0.1, 3.9), coat, rot=(0, sx * 8, 0), rough=0.8, bevel=0.2)  # sleeves
        k.box((0.45, 0.45, 0.4), (sx * 1.48, 0.15, 2.3), fur, bevel=0.12)                  # little paws
        k.box((0.5, 0.06, 1.6), (sx * 0.5, 0.77, 4.6), "#e2e8f0", rot=(0, sx * -12, 0), bevel=0.02)   # lapels
        k.box((0.6, 0.06, 0.6), (sx * 0.62, 0.77, 2.0), "#e2e8f0", bevel=0.02)              # pockets
        k.box((0.4, 0.5, 0.35), (sx * 0.45, 0.25, 0.17), mask, bevel=0.1)                   # raccoon feet
    for z in (4.5, 3.9, 1.6):
        k.sphere(0.09, (0.0, 0.78, z), "#94a3b8", rough=0.3)                                 # buttons
    k.torus(0.45, 0.06, (0, 0.55, 5.05), "#1f2937", rot=(70, 0, 0), seg=20, ring=6)          # stethoscope
    k.cyl(0.16, 0.08, (0.05, 0.85, 4.55), "#9ca3af", rot=(90, 0, 0), bevel=0.02)
    head(0, 0.05, 5.85)                                                                       # raccoon 1: on top
    head(0.05, 0.55, 3.15, 0.72, turn=-12)                                                    # 2: between buttons
    head(-0.35, 0.6, 0.95, 0.6, turn=15)                                                      # 3: under the hem
    for i in range(6):                                                                        # striped tail
        k.box((0.42, 0.42, 0.42), (0.7, -0.85 - i * 0.12, 1.5 - i * 0.32), fur if i % 2 else mask, bevel=0.12)


def hen(k, bow=False):
    """A plump white hen, about 3.3 tall, facing +y. bow: mom's pink bow on her head (mom as a hen)."""
    white, red, yel = "#f8fafc", "#ef4444", "#f59e0b"
    k.box((1.7, 2.1, 1.6), (0, 0, 1.6), white, bevel=0.55)                                  # body
    k.box((1.2, 1.1, 1.3), (0, 0.85, 2.75), white, bevel=0.4)                               # head + neck
    k.box((0.36, 0.5, 0.24), (0, 1.5, 2.75), yel, bevel=0.08)                               # beak
    k.box((0.24, 0.2, 0.45), (0, 1.38, 2.4), red, bevel=0.08)                               # wattle
    for i, y in enumerate((0.55, 0.85, 1.15)):
        k.box((0.2, 0.3, 0.42 + 0.12 * (i % 2)), (0, y, 3.5), red, bevel=0.08)            # comb
    for sx in (-1, 1):
        k.sphere(0.14, (sx * 0.4, 1.3, 3.0), "#ffffff", rough=0.2)                           # eyes
        k.sphere(0.08, (sx * 0.44, 1.38, 3.0), "#111111", rough=0.2)
        k.box((0.3, 1.5, 1.0), (sx * 0.9, -0.1, 1.7), "#e5e7eb", rot=(-10, 0, 0), bevel=0.15)   # wings
        k.box((0.16, 0.16, 0.8), (sx * 0.35, 0.1, 0.4), yel, bevel=0.04)                    # legs
        k.box((0.4, 0.55, 0.1), (sx * 0.35, 0.25, 0.05), yel, bevel=0.03)                  # feet
    for i, (x, rot) in enumerate(((-0.35, 15), (0, 0), (0.35, -15))):
        k.box((0.3, 0.3, 1.2), (x, -1.15, 2.5), white, rot=(-30, rot, 0), bevel=0.1)        # tail feathers
    if bow:
        for sx in (-1, 1):
            k.box((0.45, 0.2, 0.35), (sx * 0.3, 0.6, 3.55), "#ec4899", rot=(0, sx * 20, 0), bevel=0.08)
        k.sphere(0.13, (0, 0.6, 3.55), "#be185d")


def gatekeeper(k, pose="down", red=False):
    """The maze's Gatekeeper (2026-11-20): a hunched stone giant, mossy, heavy brow, glowing eyes (cyan, or red when
    it hunts), a big nose (it sniffs) and arms so long the fists hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms out to the sides,
    wall to wall). Build variants and swap them with show/hide to change pose or eye colour."""
    import bpy
    st, st2, moss = "#a2a6aa", "#b3b6b8", "#4f9a3f"
    eye = "#ff2a2a" if red else "#5ef2ff"
    dark = eye                                                         # cracks glow with the eyes (reads at night)
    for sx in (-1, 1):                                                                    # legs + feet
        k.box((1.2, 1.3, 2.4), (sx * 0.8, -0.1, 1.3), st, rough=0.9, bevel=0.12)
        k.box((1.5, 1.9, 0.6), (sx * 0.8, 0.15, 0.3), st2, rough=0.9, bevel=0.12)
        k.box((0.7, 0.12, 0.07), (sx * 0.8, 0.56, 1.6), dark, emit=2.5, rough=0.9, bevel=0.0)       # knee crack
    k.box((2.9, 1.5, 0.9), (0, -0.1, 2.9), st2, rough=0.9, bevel=0.15)                   # hips
    k.box((3.8, 2.1, 2.9), (0, 0.1, 4.7), st, rot=(10, 0, 0), rough=0.9, bevel=0.2)       # hunched torso
    k.box((1.6, 0.12, 0.08), (0.6, 1.2, 4.2), dark, rot=(10, 0, 20), emit=2.5, rough=0.9, bevel=0.0)    # cracks
    k.box((0.08, 0.12, 1.0), (-0.9, 1.2, 5.2), dark, rot=(10, 12, 0), emit=2.5, rough=0.9, bevel=0.0)
    for sx in (-1, 1):                                                                    # mossy shoulders
        k.box((1.5, 1.9, 0.5), (sx * 1.6, 0.0, 6.25), moss, rough=0.95, bevel=0.15)
    k.box((2.2, 2.0, 1.8), (0, 0.75, 6.8), st2, rough=0.9, bevel=0.2)                     # head
    k.box((2.4, 0.7, 0.55), (0, 1.75, 7.35), st, rough=0.9, bevel=0.12)                   # heavy brow
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.3), (sx * 0.5, 1.78, 6.95), eye, emit=9.0, rough=0.4, bevel=0.03)   # glowing eyes
    k.box((0.55, 0.7, 0.75), (0, 1.95, 6.55), st, rough=0.9, bevel=0.12)                  # big nose
    k.box((1.3, 0.12, 0.14), (0, 1.77, 6.0), "#2b2f36", rough=0.9, bevel=0.0)                  # stone mouth slit
    k.box((1.2, 1.4, 0.4), (0.2, 0.6, 7.85), moss, rough=0.95, bevel=0.12)                # moss on its head
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        parts = [k.box((1.1, 1.1, 2.8), (0, 0, -1.4), st, rough=0.9, bevel=0.12),        # upper arm
                 k.box((1.2, 1.2, 2.6), (0, 0.05, -4.0), st2, rough=0.9, bevel=0.12),     # forearm
                 k.box((1.6, 1.4, 1.3), (0, 0.1, -5.9), st, rough=0.9, bevel=0.15),       # big hand
                 k.box((0.35, 0.4, 0.8), (-0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),  # fingers
                 k.box((0.35, 0.4, 0.8), (0.0, 0.6, -6.75), st2, rough=0.9, bevel=0.06),
                 k.box((0.35, 0.4, 0.8), (0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),
                 k.box((0.6, 0.12, 0.07), (0.1, 0.6, -2.6), dark, emit=2.5, rough=0.9, bevel=0.0)]    # elbow crack
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        if pose == "reach":
            piv.rotation_euler = (math.radians(95), 0, math.radians(sx * 6))
        elif pose == "wide":
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 95), 0)
        else:
            piv.rotation_euler = (math.radians(6), math.radians(sx * 6), 0)



def worm(k, skin="#8a7356", dark="#6e5a42"):
    """A giant sand worm (2026-12-21): a ringed body rising straight out of the ground (base z 0, ~10 tall at
    scale 1; the body keeps going 12 studs under the floor so z_keys can raise it), bending forward at the top
    into a round mouth ringed with teeth, facing forward-up (+y)."""
    segs = 16
    for i in range(segs):
        u = i / (segs - 1)
        z = -12.0 + u * 20.0
        bend = max(0.0, (u - 0.62) / 0.38)                     # the top third bends toward +y
        y = 2.2 * bend ** 2
        pitch = -50.0 * bend
        r = 1.65 - 0.15 * u
        k.cyl(r, 1.25, (0, y, z), skin if i % 2 else dark, rot=(pitch, 0, 0), sides=18, rough=0.9, bevel=0.08)
        k.cyl(r + 0.08, 0.18, (0, y, z + 0.62), "#5a4835", rot=(pitch, 0, 0), sides=18, rough=0.9, bevel=0.0)
    hy, hz = 2.6, 8.4                                          # the mouth
    a = math.radians(-50.0)
    nx, nz = -math.sin(a), math.cos(a)                         # forward-up normal (0, 0.77, 0.64)
    k.cyl(1.75, 0.6, (0, hy, hz), dark, rot=(-50, 0, 0), sides=20, rough=0.9)
    k.cyl(1.35, 0.1, (0, hy + nx * 0.32, hz + nz * 0.32), "#2a0d0d", rot=(-50, 0, 0), sides=20, rough=0.9, bevel=0.0)
    for j in range(12):                                        # teeth around the rim, pointing inward
        t = 2 * math.pi * j / 12
        rx, rr = math.cos(t), math.sin(t)
        px = rx * 1.35
        py = hy + rr * 1.35 * math.cos(a) + nx * 0.4
        pz = hz + rr * 1.35 * math.sin(-a) * -1 + nz * 0.4
        k.cyl(0.2, 0.7, (px, py, pz), "#f1e9d2", r2=0.02, rot=(-50 + 90 * rr * 0.0, -90 * rx * 0.6, 0), sides=6,
              rough=0.4, bevel=0.0)


def build(style_spec, loc=(0, 0, 0), yaw=0.0, scale=1.0):
    style, _, arg = str(style_spec).partition(":")
    k = proplib.Kit("bug_" + style)
    if style == "beetle":
        beetle(k, cap=arg or None)
    elif style == "ladybug":
        ladybug(k, sash=(arg == "sash"))
    elif style == "firefly":
        firefly(k)
    elif style == "cootie":
        cootie(k)
    elif style == "queen":
        queen(k)
    elif style == "dog":
        dog(k)
    elif style == "horse":                           # "horse", "horse:tie" (dad), "horse:3:#2563eb" (race number)
        opts = arg.split(":") if arg else []
        num = next((o for o in opts if o.isdigit()), None)
        cols = [o for o in opts if o.startswith("#")]
        horse(k, coat=cols[0] if cols else "#8b5a2b", tie="tie" in opts, number=num,
              saddle=cols[1] if len(cols) > 1 else "#dc2626")
    elif style == "raccoons":
        raccoons(k)
    elif style == "hen":                             # "hen", "hen:bow" (mom)
        hen(k, bow=(arg == "bow"))
    elif style == "worm":                            # giant sand worm; rise it out of the ground with z_keys
        worm(k)
    elif style == "gatekeeper":                      # "gatekeeper", "gatekeeper:reach", "gatekeeper:wide:red"
        opts = arg.split(":") if arg else []
        gatekeeper(k, pose=next((o for o in opts if o in ("down", "reach", "wide")), "down"), red="red" in opts)
    else:
        raise ValueError("unknown creature style %r" % style_spec)
    k.root.location = loc
    k.root.rotation_euler = (0, 0, math.radians(yaw))
    k.root.scale = (scale, scale, scale)
    return k.root


def is_bug(style_spec):
    return str(style_spec).partition(":")[0] in STYLES
