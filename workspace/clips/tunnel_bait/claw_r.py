"""tunnel_bait — claw_r (kotte_horror style).

One-shot: 14 frames @ 24fps (~0.58s). Peak swipe: frame 6-7 (~45%).
Grounded FK: `spine` keeps rot=(0,0,0) with matched knee-bend drop so feet stay
100% planted while torso & right arm slash downward-across.
"""


def build(rig):
    rig.action("claw_r", fps=24, frames=14, style="kotte_horror")

    # 1. Grounded Pelvis (`spine`) + Planted Legs
    for f, a, loc in [
        (1,  -14, (0.0, -0.024, -0.006)),
        (3,  -10, (0.0, -0.012, -0.003)),
        (6,  -24, (0.0, -0.069, -0.017)),  # PEAK (~45%)
        (8,  -22, (0.0, -0.058, -0.015)),
        (14, -14, (0.0, -0.024, -0.006)),
    ]:
        rig.key("spine", f, rot=(0, 0, 0), loc=loc)
        rig.key("thigh.L", f, rot=(a, 0, 0))
        rig.key("shin.L",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.L",  f, rot=(a, 0, 0))
        rig.key("thigh.R", f, rot=(a, 0, 0))
        rig.key("shin.R",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.R",  f, rot=(a, 0, 0))

    # 2. Upper Spine
    rig.key("spine.001", 1,  rot=(12,   0,   0))
    rig.key("spine.001", 3,  rot=(2,  -24,  12))
    rig.key("spine.001", 6,  rot=(28,  26, -14))
    rig.key("spine.001", 8,  rot=(30,  32, -16))
    rig.key("spine.001", 14, rot=(12,   0,   0))

    rig.key("spine.003", 1,  rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.003", 3,  rot=(2,  -30,  14), scale=(0.93, 1.09, 0.93))
    rig.key("spine.003", 6,  rot=(26,  38, -16), scale=(1.13, 0.88, 1.13))
    rig.key("spine.003", 8,  rot=(28,  42, -18), scale=(1.04, 0.96, 1.04))
    rig.key("spine.003", 14, rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))

    # 3. Head
    rig.key("spine.006", 1,  rot=(-12,   0,   6), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 3,  rot=(-24,  22, -20), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 7,  rot=(-6,  -28,  30), scale=(1.15, 1.15, 1.15))
    rig.key("spine.006", 10, rot=(-16, -14,  14), scale=(1.03, 1.03, 1.03))
    rig.key("spine.006", 14, rot=(-12,   0,   6), scale=(1.00, 1.00, 1.00))

    # 4. Right Arm (Attacking arm)
    rig.key("upper_arm.R", 1,  rot=(30,  -6,  56))
    rig.key("upper_arm.R", 3,  rot=(-42, -24, -34))
    rig.key("upper_arm.R", 6,  rot=(98,   26,  20))
    rig.key("upper_arm.R", 8,  rot=(110,  30,  46))
    rig.key("upper_arm.R", 11, rot=(58,    8,  52))
    rig.key("upper_arm.R", 14, rot=(30,   -6,  56))

    rig.key("forearm.R", 1,  rot=(56, 0, 0))
    rig.key("forearm.R", 3,  rot=(102, 0, 0))
    rig.key("forearm.R", 6,  rot=(16, 0, 0))
    rig.key("forearm.R", 8,  rot=(48, 0, 0))
    rig.key("forearm.R", 14, rot=(56, 0, 0))

    rig.key("hand.R", 1,  rot=(26, 0,  16))
    rig.key("hand.R", 3,  rot=(-26, 0, -20))
    rig.key("hand.R", 7,  rot=(56, 0,  34))
    rig.key("hand.R", 14, rot=(26, 0,  16))

    # 5. Left Arm (Counter-balance flail)
    rig.key("upper_arm.L", 1,  rot=(26,   6, -54))
    rig.key("upper_arm.L", 4,  rot=(58,  12, -32))
    rig.key("upper_arm.L", 7,  rot=(-28, -16, -46))
    rig.key("upper_arm.L", 14, rot=(26,   6, -54))

    rig.key("forearm.L", 1,  rot=(38, 0, 0))
    rig.key("forearm.L", 7,  rot=(78, 0, 0))
    rig.key("forearm.L", 14, rot=(38, 0, 0))
