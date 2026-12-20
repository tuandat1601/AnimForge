"""tunnel_bait — death (kotte_horror style).

One-shot: 28 frames @ 24fps (~1.17s).
Vibe: Instant 3-frame startled whiplash snap -> brief uncanny knee-buckle pause
      -> heavy crooked collapse backward onto the tunnel floor -> Kotte floor
      bounce & head thud -> limp dead sprawl.
"""


def build(rig):
    rig.action("death", fps=24, frames=28, style="kotte_horror")

    # 1. Pelvis (`spine`):
    #    f1: standing stance
    #    f4: hit shock knee buckle (still upright)
    #    f9: knees give out (dropping low)
    #    f18: SLAM onto floor lying on back (spine local Y points +Z in rest,
    #         so dropping ~-0.88 along local Y / -0.22 along local Z lands pelvis on floor!)
    #    f21: small Kotte floor bounce
    #    f28: dead limp settle on floor
    rig.key("spine", 1,  rot=(0,    0,  0), loc=(0.0, -0.024, -0.006))
    rig.snap("spine", 4, rot=(-12, 14, -8), loc=(0.0, -0.065, -0.016), frames=2)
    rig.key("spine", 9,  rot=(-22, 10, -6), loc=(0.0, -0.260, -0.065))
    rig.key("spine", 18, rot=(-84,  8, 12), loc=(0.0, -0.975, -0.244))  # FLOOR SLAM!
    rig.key("spine", 21, rot=(-78,  8, 10), loc=(0.0, -0.935, -0.234))  # Kotte bounce
    rig.key("spine", 25, rot=(-85,  8, 12), loc=(0.0, -0.980, -0.246))  # settle
    rig.key("spine", 28, rot=(-85,  8, 12), loc=(0.0, -0.980, -0.246))

    # 2. Upper Spine: shock arch -> slump -> flat thud on floor
    rig.key("spine.001", 1,  rot=(12,   0,   0))
    rig.snap("spine.001", 4, rot=(-24, 16, -12), frames=2)
    rig.key("spine.001", 9,  rot=(18,   8, -10))
    rig.key("spine.001", 18, rot=(-6,   4,   6))
    rig.key("spine.001", 21, rot=(4,    4,   4))
    rig.key("spine.001", 28, rot=(-4,   4,   6))

    rig.key("spine.003", 1,  rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.snap("spine.003", 4, rot=(-26, 20, -14), scale=(0.91, 1.13, 0.91), frames=2)
    rig.key("spine.003", 9,  rot=(22,   6, -12), scale=(1.06, 0.94, 1.06))
    rig.key("spine.003", 18, rot=(-8,   4,   8), scale=(1.12, 0.89, 1.12))  # floor squash
    rig.key("spine.003", 21, rot=(2,    4,   6), scale=(0.98, 1.03, 0.98))
    rig.key("spine.003", 28, rot=(-4,   4,   8), scale=(1.00, 1.00, 1.00))

    # 3. Head (`spine.006`): startled snap -> flops forward -> slams back onto floor & lolls sideways
    rig.key("spine.006", 1,  rot=(-10,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.snap("spine.006", 4, rot=(-46, -20,  28), scale=(1.16, 1.16, 1.16), frames=2)
    rig.key("spine.006", 9,  rot=(26,   10, -18), scale=(1.02, 1.02, 1.02))
    rig.key("spine.006", 19, rot=(-34, -18,  32), scale=(1.10, 0.94, 1.10))  # head thud (1f lag!)
    rig.key("spine.006", 22, rot=(-16, -14,  24), scale=(1.00, 1.00, 1.00))  # mini bounce
    rig.key("spine.006", 28, rot=(-22, -26,  38), scale=(1.00, 1.00, 1.00))  # lolled dead sideways

    # 4. Arms: flung wide on hit -> drop limp -> sprawl flat & crooked on the floor
    rig.key("upper_arm.L", 1,  rot=(26,   6, -54))
    rig.snap("upper_arm.L", 4, rot=(-26, -18,  26), frames=2)  # startled flail up
    rig.key("upper_arm.L", 10, rot=(42,   8, -32))
    rig.key("upper_arm.L", 19, rot=(-12, -10, -18))            # flops wide onto floor (1f lag)
    rig.key("upper_arm.L", 22, rot=(-4,   -8, -24))
    rig.key("upper_arm.L", 28, rot=(-10, -12, -20))

    rig.key("forearm.L", 1,  rot=(38, 0, 0))
    rig.snap("forearm.L", 4, rot=(16, 0, 0), frames=2)
    rig.key("forearm.L", 11, rot=(74, 0, 0))
    rig.key("forearm.L", 20, rot=(28, 0, 0))
    rig.key("forearm.L", 28, rot=(34, 0, 0))

    rig.key("hand.L", 1,  rot=(22, 0, -14))
    rig.key("hand.L", 4,  rot=(-18, 0, 16))
    rig.key("hand.L", 21, rot=(32, 0, -24))
    rig.key("hand.L", 28, rot=(26, 0, -18))

    rig.key("upper_arm.R", 1,  rot=(30,  -6,  56))
    rig.snap("upper_arm.R", 4, rot=(-20,  20, -20), frames=2)
    rig.key("upper_arm.R", 10, rot=(50,  -8,  36))
    rig.key("upper_arm.R", 19, rot=(-8,   12,  26))            # flops wide asymmetric
    rig.key("upper_arm.R", 22, rot=(2,     8,  32))
    rig.key("upper_arm.R", 28, rot=(-6,   14,  28))

    rig.key("forearm.R", 1,  rot=(56, 0, 0))
    rig.snap("forearm.R", 4, rot=(18, 0, 0), frames=2)
    rig.key("forearm.R", 11, rot=(86, 0, 0))
    rig.key("forearm.R", 20, rot=(44, 0, 0))
    rig.key("forearm.R", 28, rot=(52, 0, 0))

    rig.key("hand.R", 1,  rot=(26, 0,  16))
    rig.key("hand.R", 4,  rot=(-16, 0, -14))
    rig.key("hand.R", 21, rot=(38, 0,  26))
    rig.key("hand.R", 28, rot=(32, 0,  22))

    # 5. Legs: buckle deeply -> sprawl crookedly on floor
    # Left leg stays slightly bent knee-up
    rig.key("thigh.L", 1,  rot=(-14, 0,  0))
    rig.key("thigh.L", 4,  rot=(-22, 0, -4))
    rig.key("thigh.L", 9,  rot=(-42, 0, -8))
    rig.key("thigh.L", 18, rot=(-28, 0, -14))
    rig.key("thigh.L", 22, rot=(-22, 0, -16))
    rig.key("thigh.L", 28, rot=(-24, 0, -16))

    rig.key("shin.L", 1,  rot=(28, 0, 0))
    rig.key("shin.L", 4,  rot=(44, 0, 0))
    rig.key("shin.L", 9,  rot=(88, 0, 0))
    rig.key("shin.L", 18, rot=(52, 0, 0))
    rig.key("shin.L", 28, rot=(46, 0, 0))

    rig.key("foot.L", 1,  rot=(-14, 0, 0))
    rig.key("foot.L", 18, rot=(28,  0, 0))
    rig.key("foot.L", 28, rot=(34,  0, 0))

    # Right leg flops straighter & outward
    rig.key("thigh.R", 1,  rot=(-14, 0,  0))
    rig.key("thigh.R", 4,  rot=(-18, 0,  6))
    rig.key("thigh.R", 9,  rot=(-34, 0, 10))
    rig.key("thigh.R", 18, rot=(-8,  0, 18))
    rig.key("thigh.R", 22, rot=(-4,  0, 20))
    rig.key("thigh.R", 28, rot=(-6,  0, 20))

    rig.key("shin.R", 1,  rot=(28, 0, 0))
    rig.key("shin.R", 4,  rot=(36, 0, 0))
    rig.key("shin.R", 9,  rot=(74, 0, 0))
    rig.key("shin.R", 18, rot=(18, 0, 0))
    rig.key("shin.R", 28, rot=(14, 0, 0))

    rig.key("foot.R", 1,  rot=(-14, 0, 0))
    rig.key("foot.R", 18, rot=(32,  0, 0))
    rig.key("foot.R", 28, rot=(38,  0, 0))
