"""tunnel_bait — grab_bite (kotte_horror style).

One-shot: 22 frames @ 24fps (~0.92s). Peak bite: frame 11 (50%).
Grounded FK: `spine` keeps rot=(0,0,0) with matched knee-bend drop so feet stay
100% glued to the floor during grab, yank, and chomp.
"""


def build(rig):
    rig.action("grab_bite", fps=24, frames=22, style="kotte_horror")

    # 1. Grounded Pelvis (`spine`) + Planted Legs
    for f, a, loc in [
        (1,  -14, (0.0, -0.024, -0.006)),
        (5,  -20, (0.0, -0.048, -0.012)),  # crouch on reach
        (8,  -10, (0.0, -0.012, -0.003)),  # rise/yank back
        (11, -28, (0.0, -0.094, -0.024)),  # deep crouch on PEAK BITE (50%)
        (15, -24, (0.0, -0.069, -0.017)),  # gnaw hold
        (22, -14, (0.0, -0.024, -0.006)),
    ]:
        rig.key("spine", f, rot=(0, 0, 0), loc=loc)
        rig.key("thigh.L", f, rot=(a, 0, 0))
        rig.key("shin.L",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.L",  f, rot=(a, 0, 0))
        rig.key("thigh.R", f, rot=(a, 0, 0))
        rig.key("shin.R",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.R",  f, rot=(a, 0, 0))

    # 2. Upper Spine: lunge -> yank -> snap chomp -> recover
    rig.key("spine.001", 1,  rot=(12, 0,  0))
    rig.key("spine.001", 5,  rot=(24, 0, -4))
    rig.key("spine.001", 8,  rot=(2,  0,  4))
    rig.key("spine.001", 11, rot=(34, 0, -6))
    rig.key("spine.001", 15, rot=(28, 0,  6))
    rig.key("spine.001", 22, rot=(12, 0,  0))

    rig.key("spine.003", 1,  rot=(14,  0,  0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.003", 5,  rot=(22,  0, -4), scale=(0.94, 1.07, 0.94))
    rig.key("spine.003", 8,  rot=(-8,  0,  4), scale=(0.92, 1.12, 0.92))
    rig.key("spine.003", 11, rot=(32,  0, -8), scale=(1.14, 0.87, 1.14))
    rig.key("spine.003", 15, rot=(28,  0,  6), scale=(1.08, 0.92, 1.08))
    rig.key("spine.003", 22, rot=(14,  0,  0), scale=(1.00, 1.00, 1.00))

    # 3. Neck & Head: rears back at f8 -> 2f SNAP CHOMP at f11 + 1.24x pop + gnaw shake
    rig.key("spine.005", 1,  rot=(12, 0,  0))
    rig.key("spine.005", 8,  rot=(-28, 0,  8))
    rig.snap("spine.005", 11, rot=(36, 0, -10), frames=2)
    rig.key("spine.005", 16, rot=(24, 0,  8))
    rig.key("spine.005", 22, rot=(12, 0,  0))

    rig.key("spine.006", 1,  rot=(-10, 0,  0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 8,  rot=(-38, 0, 14), scale=(0.94, 1.12, 0.94))
    rig.snap("spine.006", 11, rot=(28, 0, -18), scale=(1.24, 1.24, 1.24), frames=2)
    rig.shake("spine.006", 11, 16, deg=11.0, freq=2, axis="XYZ", seed=31, decay=True)
    rig.key("spine.006", 22, rot=(-10, 0,  0), scale=(1.00, 1.00, 1.00))

    # 4. Both Arms: grab wide -> yank inward -> clamp -> release
    rig.key("upper_arm.L", 1,  rot=(28,   6, -54))
    rig.key("upper_arm.L", 5,  rot=(88, -18, -14))
    rig.key("upper_arm.L", 9,  rot=(64,  18, -42))
    rig.key("upper_arm.L", 15, rot=(68,  20, -40))
    rig.key("upper_arm.L", 22, rot=(28,   6, -54))

    rig.key("forearm.L", 1,  rot=(38, 0, 0))
    rig.key("forearm.L", 5,  rot=(18, 0, 0))
    rig.key("forearm.L", 9,  rot=(108, 0, 0))
    rig.key("forearm.L", 15, rot=(104, 0, 0))
    rig.key("forearm.L", 22, rot=(38, 0, 0))

    rig.key("hand.L", 1,  rot=(22, 0, -14))
    rig.key("hand.L", 5,  rot=(-12, 0, 10))
    rig.key("hand.L", 9,  rot=(52, 0, -24))
    rig.key("hand.L", 15, rot=(48, 0, -22))
    rig.key("hand.L", 22, rot=(22, 0, -14))

    rig.key("upper_arm.R", 1,  rot=(30,  -6,  56))
    rig.key("upper_arm.R", 5,  rot=(88,  18,  14))
    rig.key("upper_arm.R", 9,  rot=(64, -18,  42))
    rig.key("upper_arm.R", 15, rot=(68, -20,  40))
    rig.key("upper_arm.R", 22, rot=(30,  -6,  56))

    rig.key("forearm.R", 1,  rot=(56, 0, 0))
    rig.key("forearm.R", 5,  rot=(18, 0, 0))
    rig.key("forearm.R", 9,  rot=(108, 0, 0))
    rig.key("forearm.R", 15, rot=(104, 0, 0))
    rig.key("forearm.R", 22, rot=(56, 0, 0))

    rig.key("hand.R", 1,  rot=(26, 0,  16))
    rig.key("hand.R", 5,  rot=(-12, 0, -10))
    rig.key("hand.R", 9,  rot=(52, 0,  24))
    rig.key("hand.R", 15, rot=(48, 0,  22))
    rig.key("hand.R", 22, rot=(26, 0,  16))
