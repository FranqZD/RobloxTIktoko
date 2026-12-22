"""living_room: a family living room ("la sala") (saved set; metadata in living_room.json).

A grey couch on screen-left facing +x (seats "couch" (-6.6, -3) and "couch2" (-6.6, 0.4), yaw -90, top 1.7); put the
TV prop (`tv_big`, yaw 90) on screen-right around (7, -1.5) so a beam crosses the frame. Back wall: window with
curtains, framed pictures, a bookshelf, a floor lamp and a plant; a rug in the middle. Built for "el que se proyecta".
"""
from _room import room, lib
from sets import Batch, mat, emit_mat
import sets_school as K


def build(rng, lk):
    X0, X1, Y0, Y1, H = -15.0, 15.0, -11.0, 10.0, 10.0
    trim, glass = mat("lr_trim", "#ffffff", 0.5), emit_mat("lr_window", "#d6ecff", 1.6)
    curtain = mat("lr_curtain", "#c2410c", 0.9)

    def back(B):
        B.box((-2.0, Y0 + 0.3, 6.0), (6.0, 0.2, 4.4), trim)                            # window
        B.box((-2.0, Y0 + 0.42, 6.0), (5.4, 0.1, 3.8), glass)
        B.box((-2.0, Y0 + 0.5, 6.0), (0.2, 0.1, 3.8), trim)
        for x in (-5.6, 1.6):
            B.box((x, Y0 + 0.6, 5.6), (1.4, 0.3, 6.4), curtain)
        for (x, z, w, h, c) in ((-10.5, 6.5, 2.6, 2.0, "#fde68a"), (-10.5, 4.0, 1.8, 1.6, "#a7f3d0"),
                                (5.6, 6.8, 2.2, 2.8, "#bfdbfe")):                     # framed pictures
            B.box((x, Y0 + 0.32, z), (w + 0.3, 0.12, h + 0.3), mat("lr_frame", "#3f2a1d", 0.6))
            B.box((x, Y0 + 0.4, z), (w, 0.06, h), mat("lr_pic_" + c[1:], c, 0.6))

    def right(B):
        B.box((X1 - 0.8, -7.5, 3.0), (1.2, 4.5, 6.0), mat("lr_shelf", "#7c522c", 0.7))   # bookshelf
        for i, z in enumerate((1.2, 2.6, 4.0, 5.4)):
            for j in range(6):
                c = ("#ef4444", "#3b82f6", "#facc15", "#22c55e", "#a855f7", "#f97316")[(i + j) % 6]
                B.box((X1 - 1.3, -9.2 + j * 0.65, z + 0.5), (0.3, 0.5, 0.9 + 0.15 * (j % 2)), mat("lr_book" + c[1:], c, 0.6))

    room("lr", X0, X1, Y0, Y1, H, ("#b07a4a", "#9c6a3e"), "#f6e7d2", "#d9b48c", dict(back=back, right=right))
    F = Batch("lr_furniture")
    sofa, sofa2 = mat("lr_sofa", "#64748b", 0.9), mat("lr_sofa2", "#475569", 0.9)
    F.box((-6.6, -1.3, 0.85), (2.8, 7.8, 1.7), sofa)                                     # seat
    F.box((-8.3, -1.3, 2.3), (0.9, 7.8, 3.0), sofa2)                                     # back rest
    for y in (-5.4, 2.8):
        F.box((-6.9, y, 1.5), (3.4, 0.8, 2.4), sofa2)                                    # arms
    for y in (-3.0, 0.4):
        F.box((-6.4, y, 1.82), (2.4, 3.0, 0.3), mat("lr_cushion", "#94a3b8", 0.9))
    F.box((0.0, 0.0, 0.03), (9.0, 7.0, 0.06), mat("lr_rug", "#e0d6f5", 0.95))            # rug
    F.box((0.5, -1.5, 0.75), (2.6, 1.6, 0.12), mat("lr_table", "#7c522c", 0.6))         # coffee table
    for (x, y) in ((-0.6, -2.1), (1.6, -2.1), (-0.6, -0.9), (1.6, -0.9)):
        F.box((x, y, 0.36), (0.16, 0.16, 0.72), mat("lr_table", "#7c522c", 0.6))
    F.box((11.5, -9.6, 0.6), (1.2, 1.2, 1.2), mat("lr_pot", "#b45309", 0.7))            # plant
    F.cone((11.5, -9.6, 1.2), 1.2, 0.2, 2.6, mat("lr_leaf", "#15803d", 0.8), sides=8)
    F.box((-12.5, -9.5, 2.8), (0.2, 0.2, 5.6), mat("lr_lamp", "#1f2937", 0.4))          # floor lamp
    F.cone((-12.5, -9.5, 5.4), 0.8, 0.5, 1.2, emit_mat("lr_shade", "#fff1c2", 1.5), sides=12)
    F.build()
