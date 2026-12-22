"""Check for "el pueblo sin agua" (2026-12-21): python bounce/run.py bounce/scenes/deserttest.py --fps 24 --sheet-only
The desert town, the suited villagers + the stranger, a giant worm rising out of the sand, the water jet."""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa


def build():
    S = anim.Scene("deserttest", duration=8 / 24, set_name="desert_town")
    if os.environ.get("LOOK"):
        S.look = os.environ["LOOK"]
    who = ["tomas", "abuela_t", "jefe", "forastero", "aldea1", "aldea4"]
    acts = [S.actor(w, avatar=w, x=-8 + i * 3.2, y=0, yaw=0) for i, w in enumerate(who)]
    keys = [(t / 12.0, 0.0, -30.0, 0.0, 0.0, 0.0) for t in range(8)]
    S.props.append(dict(kind="turkey", pos=(0, -30, 0.0), yaw=0, scale=2.6, path=keys, style="worm"))
    S.props.append(dict(kind="lib", prop="geyser", name="agua", pos=(18.0, -8.0, 0.0), yaw=0, scale=1.0, size=(4, 4, 33)))
    C.shot(S, 0 / 24, acts, size="group", height="chest", az=0, move="hold")
    C.shot(S, 1 / 24, acts[0], size="close", height="chest", az=20, move="hold")
    C.shot(S, 2 / 24, acts[3], size="medium", height="chest", az=-20, move="hold")
    C.shot(S, 3 / 24, dict(pos=(0, -30, 0), size=(8, 8, 26)), size="wide", height="ground", az=0, move="hold")
    C.shot(S, 4 / 24, dict(pos=(0, -30, 0), size=(8, 8, 26)), size="medium", height="chest", az=30, move="hold")
    C.shot(S, 5 / 24, dict(pos=(18, -8, 0), size=(4, 4, 33)), size="wide", height="ground", az=0, move="hold")
    C.shot(S, 6 / 24, acts, size="group", height="high", az=40, move="hold")
    C.shot(S, 7 / 24, acts[2], size="close", height="chest", az=0, move="hold")
    return S
