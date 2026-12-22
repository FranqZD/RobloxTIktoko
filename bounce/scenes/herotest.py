"""Check for "el que se proyecta" (2026-12-21): python bounce/run.py bounce/scenes/herotest.py --fps 24 --sheet-only
Living room: Scott (visor) fires eye beams across the room at the big TV, which explodes (fireball, smoke, debris).
Then Scott with the visor off, Doom and the three heroes. LOOK=green tests the villain sky (SET=school_front)."""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, act as A  # noqa
import plan_story as P  # noqa


def build():
    S = anim.Scene("herotest", duration=12 / 24, set_name=os.environ.get("SET", "living_room"))
    if os.environ.get("LOOK"):
        S.look = os.environ["LOOK"]
    sc = S.actor("scott", avatar="scott", x=-2.0, y=-1.5, yaw=-90)
    tv = (7.0, -1.5, 3.2)
    S.props.append(dict(kind="lib", prop="tv_big", name="tele", pos=(7.0, -1.5, 0.0), yaw=90, scale=1.0,
                        size=(5.4, 1.6, 4.7), vis=[[0.0, True], [6 / 24, False]]))
    S.props.append(dict(kind="lib", prop="tv_broken", name="tele rota", pos=(7.0, -1.5, 0.0), yaw=90, scale=1.0,
                        size=(5.4, 2.6, 4.4), vis=[[0.0, False], [6 / 24, True]]))
    sc.laser_keys = [(0.0, 5 / 24, dict(target=tv))]
    sc.visor_keys = [(0.0, True), (8 / 24, False)]
    S.effect(3 / 24, "boom", pos=tv, size=1.6, debris=["#0f1115", "#1e3a8a", "#6b4426"])
    sc.face(0.0, "furious")
    d = S.actor("doom", avatar="doom", x=-20.0, y=0.0, yaw=20)
    hs = [S.actor(h, avatar=h, x=-26.0 - 3.5 * i, y=1.0, yaw=0) for i, h in enumerate(("hero_a", "hero_b", "hero_c"))]
    for f in range(4):
        C.shot(S, f / 24, sc, size="wide", height="chest", az=0, move="hold")
    C.shot(S, 2 / 24, [sc], size="medium", height="chest", az=-60, move="hold")
    C.shot(S, 4 / 24, [sc], size="wide", height="high", az=-20, move="hold")
    for f in range(5, 8):
        C.shot(S, f / 24, [sc], size="wide", height="chest", az=0, move="hold")
    C.shot(S, 8 / 24, sc, size="close", height="chest", az=-80, move="hold")
    C.shot(S, 9 / 24, d, size="medium", height="chest", az=10, move="hold")
    C.shot(S, 10 / 24, d, size="close", height="chest", az=-30, move="hold")
    C.shot(S, 11 / 24, hs, size="group", height="chest", az=0, move="hold")
    return S
