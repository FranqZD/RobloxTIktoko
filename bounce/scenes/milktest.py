"""Check for "papá salió por leche" (2026-12-20): python bounce/run.py bounce/scenes/milktest.py --fps 24 --sheet-only
Frames: dad with a giant belly holding milk; dad as a horse (tie); a race horse; the raccoon doctor; mom as a hen;
dad holding a carrot / a vase / money bag; a tombstone."""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, act as A  # noqa
import plan_story as P  # noqa

CRE = [("horse:tie", 1.0), ("horse:3:#f8fafc:#2563eb", 1.0), ("raccoons", 1.0), ("hen:bow", 1.0), ("dog", 0.8)]
HANDS = ["milk", "carrot", "flower_vase", "money_bag"]


def build():
    n = 1 + len(CRE) + len(HANDS) + 1
    S = anim.Scene("milktest", duration=n / 24, set_name=os.environ.get("SET", "farm"))
    k = 0
    d = S.actor("dad", avatar="dad", x=0.0, y=0.0, yaw=0)
    P.girth_to(d, 0.0, 1.6, 0.0)
    P.hold_item(d, "milk", 0.0, S.duration)
    A.pose(d, 0.0, {"rarm.swing": 88, "rarm.raise": -4})
    C.shot(S, 0.0, d, size="medium", height="chest", az=35, move="hold")
    k += 1
    for j, (style, sc) in enumerate(CRE):
        x, y = -40.0 + j * 16.0, 20.0
        keys = [(t / 12.0, x, y, 20.0, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
        S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=20.0, scale=sc, path=keys, style=style))
        h = 6.5 * sc
        C.shot(S, k / 24, dict(pos=(x, y, 0), size=(3 * sc, 4 * sc, h)), size="medium", height="chest", az=30, move="hold")
        k += 1
    for j, item in enumerate(HANDS):
        a = S.actor("h%d" % j, avatar="red", x=30.0 + j * 8, y=0.0, yaw=0)
        P.hold_item(a, item, 0.0, S.duration)
        A.pose(a, 0.0, {"rarm.swing": 88, "rarm.raise": -4})
        C.shot(S, k / 24, a, size="close", height="chest", az=30, move="hold")
        k += 1
    S.props.append(dict(kind="lib", prop="tombstone", name="tomb", pos=(-30.0, -2.0, 0.0), yaw=0, scale=1.0,
                        size=(2.6, 2.0, 3.7)))
    C.shot(S, k / 24, dict(pos=(-30.0, -2.0, 0), size=(3, 3, 4)), size="medium", height="chest", az=15, move="hold")
    return S
