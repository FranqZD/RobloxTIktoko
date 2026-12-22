"""classroom: a school classroom ("el salón") (saved set; metadata in classroom.json).

A chalkboard prop on the back wall (y -10.3, "EXAMEN"), the teacher's desk on screen-left at (-8, -6), rows of
student desks on both sides of a clear middle aisle (x -3..3 stays empty for actors), windows on the right wall,
posters, a clock, a globe. Built for "el que se proyecta".
"""
from _room import room, lib
from sets import Batch, mat, emit_mat


def build(rng, lk):
    X0, X1, Y0, Y1, H = -16.0, 16.0, -11.0, 12.0, 10.5
    trim, glass = mat("cr_trim", "#ffffff", 0.5), emit_mat("cr_window", "#d6ecff", 1.6)

    def back(B):
        B.box((11.0, Y0 + 0.35, 7.6), (1.4, 0.12, 1.4), mat("cr_clock", "#f8fafc", 0.4))   # clock
        B.box((11.0, Y0 + 0.43, 7.8), (0.08, 0.05, 0.5), mat("cr_ink", "#111827", 0.5))
        for (x, c) in ((-12.5, "#fca5a5"), (-10.0, "#93c5fd"), (12.5, "#fde047")):
            B.box((x, Y0 + 0.32, 6.5), (2.0, 0.08, 2.6), mat("cr_poster" + c[1:], c, 0.6))

    def right(B):
        for y in (-6.0, 0.0, 6.0):
            B.box((X1 - 0.3, y, 6.0), (0.2, 4.0, 4.0), trim)
            B.box((X1 - 0.42, y, 6.0), (0.1, 3.4, 3.4), glass)

    room("cr", X0, X1, Y0, Y1, H, ("#d6d3d1", "#c4c0bc"), "#fef3c7", "#a7c4a0", dict(back=back, right=right))
    lib("chalkboard", -1.0, Y0 + 0.4, 0)
    F = Batch("cr_furniture")
    top, leg, chair = mat("cr_desk", "#d4a373", 0.6), mat("cr_leg", "#64748b", 0.4), mat("cr_chair", "#2563eb", 0.6)
    F.box((-9.0, -6.0, 2.6), (4.6, 2.4, 0.25), mat("cr_tdesk", "#8b5a2b", 0.6))              # teacher's desk
    F.box((-9.0, -6.0, 1.25), (4.4, 2.2, 2.5), mat("cr_tdesk2", "#7c4a24", 0.7))
    F.box((-10.0, -6.0, 3.05), (0.9, 0.9, 0.7), mat("cr_apple", "#dc2626", 0.5))              # apple
    for x in (-11.0, -6.0, 6.0, 11.0):
        for y in (-1.0, 4.5):
            if (x, y) == (6.0, 4.5):
                continue
            F.box((x, y, 2.2), (3.0, 2.0, 0.2), top)
            for dx in (-1.3, 1.3):
                F.box((x + dx, y, 1.05), (0.15, 0.15, 2.1), leg)
            F.box((x, y + 1.8, 1.4), (1.8, 1.6, 0.18), chair)
            F.box((x, y + 2.6, 2.3), (1.8, 0.18, 1.8), chair)
            F.box((x + 0.3, y - 0.1, 2.36), (1.2, 0.9, 0.08), mat("cr_paper", "#ffffff", 0.7))
    F.build()
