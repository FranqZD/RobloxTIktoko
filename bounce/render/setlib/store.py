"""store: a small corner store ("la tienda") (saved set; metadata in store.json).

Full grocery shelves along the back wall with one emptied shelf (`empty_shelf` prop, "AGOTADO") in the middle at
(0, -9.2); a checkout counter with a till on screen-right at (8, -3) (the shopkeeper stands behind it, around
(8, -5.5)); fridges on the left wall, a fruit stand, hanging sale signs. Built for "el que se proyecta".
"""
from _room import room, lib
from sets import Batch, mat, emit_mat
import sets_school as K

COLS = ("#ef4444", "#f59e0b", "#22c55e", "#3b82f6", "#a855f7", "#ec4899", "#14b8a6", "#facc15")


def build(rng, lk):
    X0, X1, Y0, Y1, H = -15.0, 15.0, -11.0, 10.0, 10.0

    def back(B):
        for x0 in (-13.0, 4.0):
            B.box((x0 + 4.5, Y0 + 0.9, 2.6), (9.0, 1.4, 5.2), mat("st_shelf", "#cbd5e1", 0.5))
            for i, z in enumerate((0.9, 2.3, 3.7, 5.0)):
                for j in range(12):
                    c = COLS[(i * 3 + j) % len(COLS)]
                    h = 0.9 + 0.2 * ((i + j) % 3)
                    B.box((x0 + 0.5 + j * 0.72, Y0 + 1.5, z + h / 2), (0.6, 0.5, h), mat("st_item" + c[1:], c, 0.5))
        B.box((0, Y0 + 0.3, 8.4), (8.0, 0.1, 1.3), mat("st_sign", "#16a34a", 0.6))

    def left(B):
        for y in (-8.0, -4.0, 0.0):
            B.box((X0 + 1.0, y, 3.2), (1.8, 3.8, 6.4), mat("st_fridge", "#e2e8f0", 0.3))
            B.box((X0 + 1.95, y, 3.4), (0.1, 3.4, 5.6), emit_mat("st_fridge_glass", "#cffafe", 0.8))
            for k in range(4):
                for m in range(3):
                    c = COLS[(k + m * 2) % len(COLS)]
                    B.box((X0 + 1.7, y - 1.1 + m * 1.1, 1.3 + k * 1.3), (0.3, 0.6, 0.9), mat("st_drink" + c[1:], c, 0.4))

    room("st", X0, X1, Y0, Y1, H, ("#e7e5e4", "#d6d3d1"), "#fefce8", "#fca5a5", dict(back=back, left=left))
    K.text("TIENDA", (0, Y0 + 0.4, 8.4), 0.8, "#ffffff", emit=1.0)
    lib("empty_shelf", 0.0, Y0 + 1.8, 0)
    F = Batch("st_furniture")
    F.box((8.0, -3.0, 1.5), (5.0, 2.0, 3.0), mat("st_counter", "#7c4a24", 0.6))           # checkout counter
    F.box((8.0, -3.0, 3.08), (5.2, 2.2, 0.16), mat("st_ctop", "#f8fafc", 0.4))
    F.box((9.4, -3.0, 3.6), (1.4, 1.2, 0.9), mat("st_till", "#1f2937", 0.4))             # till
    F.box((9.4, -2.42, 3.8), (1.0, 0.05, 0.4), emit_mat("st_till_screen", "#22c55e", 1.2))
    F.box((-9.0, 4.0, 1.2), (3.0, 2.0, 2.4), mat("st_stand", "#a16207", 0.7))             # fruit stand
    for k in range(10):
        c = ("#ef4444", "#facc15", "#f97316", "#84cc16")[k % 4]
        F.box((-10.2 + (k % 5) * 0.6, 3.5 + (k // 5) * 0.9, 2.6), (0.5, 0.5, 0.5), mat("st_fruit" + c[1:], c, 0.5))
    for x in (-6.0, 6.0):
        F.box((x, 0.0, 8.6), (2.4, 0.08, 1.4), mat("st_sale", "#facc15", 0.6))            # hanging sale signs
    F.build()
