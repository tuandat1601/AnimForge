"""tunnel_bait — claw_l (kotte_horror style).

One-shot: 14 frames @ 24fps (~0.58s). Peak swipe: frame 6-7 (~45%).
Grounded FK: `spine` keeps rot=(0,0,0) with matched knee-bend drop so feet stay
100% planted while torso & left arm whip across.
"""


def build(rig):
    rig.action("claw_l", fps=24, frames=14, style="kotte_horror")

    # 1. Grounded Pelvis (`spine`) + Planted Legs
    for f, a, loc in [
        (1,  -14, (0.0, -0.024, -0.006)),
        (3,  -10, (0.0, -0.012, -0.003)),  # rise slightly on windup
        (6,  -24, (0.0, -0.069, -0.017)),  # deep lunge brace at PEAK (~45%)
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

    # 2. Upper Spine: windup twist left -> violent slash twist right -> recover
    rig.key("spine.001", 1,  rot=(12,   0,   0))
    rig.key("spine.001", 3,  rot=(4,   22, -10))
    rig.key("spine.001", 6,  rot=(26, -26,  12))
    rig.key("spine.001", 8,  rot=(28, -30,  14))
    rig.key("spine.001", 14, rot=(12,   0,   0))

    rig.key("spine.003", 1,  rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.003", 3,  rot=(4,   28, -12), scale=(0.94, 1.08, 0.94))
    rig.key("spine.003", 6,  rot=(24, -36,  14), scale=(1.12, 0.89, 1.12))
    rig.key("spine.003", 8,  rot=(26, -40,  16), scale=(1.04, 0.96, 1.04))
    rig.key("spine.003", 14, rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))

    # 3. Head: snaps aggressively with Kotte pop at peak
    rig.key("spine.006", 1,  rot=(-12,   0,  -6), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 3,  rot=(-22, -20,  18), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 7,  rot=(-8,   26, -28), scale=(1.14, 1.14, 1.14))
    rig.key("spine.006", 10, rot=(-16,  14, -14), scale=(1.03, 1.03, 1.03))
    rig.key("spine.006", 14, rot=(-12,   0,  -6), scale=(1.00, 1.00, 1.00))

    # 4. Left Arm (Attacking arm)
    rig.key("upper_arm.L", 1,  rot=(28,   6, -54))
    rig.key("upper_arm.L", 3,  rot=(-38, 22,  26))
    rig.key("upper_arm.L", 6,  rot=(96, -24, -18))   # PEAK slash (~45%)
    rig.key("upper_arm.L", 8,  rot=(108, -28, -42))  # Kotte overshoot
    rig.key("upper_arm.L", 11, rot=(56,  -8, -50))
    rig.key("upper_arm.L", 14, rot=(28,   6, -54))

    rig.key("forearm.L", 1,  rot=(38, 0, 0))
    rig.key("forearm.L", 3,  rot=(95, 0, 0))
    rig.key("forearm.L", 6,  rot=(18, 0, 0))
    rig.key("forearm.L", 8,  rot=(44, 0, 0))
    rig.key("forearm.L", 14, rot=(38, 0, 0))

    rig.key("hand.L", 1,  rot=(22, 0, -14))
    rig.key("hand.L", 3,  rot=(-24, 0, 18))
    rig.key("hand.L", 7,  rot=(54, 0, -32))
    rig.key("hand.L", 14, rot=(22, 0, -14))

    # 5. Right Arm (Counter-balance flail)
    rig.key("upper_arm.R", 1,  rot=(30,  -6, 56))
    rig.key("upper_arm.R", 4,  rot=(56, -12, 34))
    rig.key("upper_arm.R", 7,  rot=(-24, 16, 48))
    rig.key("upper_arm.R", 14, rot=(30,  -6, 56))

    rig.key("forearm.R", 1,  rot=(60, 0, 0))
    rig.key("forearm.R", 7,  rot=(82, 0, 0))
    rig.key("forearm.R", 14, rot=(60, 0, 0))
