"""tunnel_bait — breach_leap (kotte_horror style).

One-shot: 36 frames @ 24fps (1.50s).
Phase 1 of barricade breach:
- f1..f18 (0.75s): Slow wide deep squat gathering spring power, arms pulled low-back.
- f19..f26 (0.33s): Explosive upward leap with wide athletic legs and arms reaching up.
- f27..f36 (0.42s): Slams FLAT into gecko wall-cling pose (matches breach_climb f1 exactly!).
"""


def build(rig):
    rig.action("breach_leap", fps=24, frames=36, style="kotte_horror")

    # 1. Pelvis (`spine`) — slow wide squat -> explosive upward leap -> flat gecko wall-cling
    rig.key("spine", 1,  rot=(0,  0,  0), loc=(0.0,  -0.024, -0.006), interp="BEZIER")
    rig.key("spine", 9,  rot=(8,  0,  0), loc=(0.0,  -0.220, -0.055), interp="BEZIER")
    rig.key("spine", 18, rot=(18, 0,  0), loc=(0.0,  -0.460, -0.115), interp="BEZIER")
    rig.key("spine", 24, rot=(6,  0,  0), loc=(0.0,   0.220,  0.055), interp="BEZIER")
    rig.key("spine", 30, rot=(0,  2,  8), loc=(0.02,  0.060,  0.010), interp="BEZIER")
    rig.key("spine", 36, rot=(0,  3, 12), loc=(0.04,  0.020,  0.000), interp="BEZIER")

    # 2. Legs — wide squat -> airborne -> wide gecko frog-sprawl flat on wall (matches breach_climb f1)
    for f, tl, sl, fl, tr, sr, fr in [
        (1,  (-14, 0,  -8), (28,  0,   0), (-14, 0,  0), (-14, 0,   8), (28,  0,    0), (-14, 0,   0)),
        (9,  (-42, 0, -14), (84,  0,   0), (-42, 0,  0), (-42, 0,  14), (84,  0,    0), (-42, 0,   0)),
        (18, (-68, 0, -20), (132, 0,   0), (-64, 0,  0), (-68, 0,  20), (132, 0,    0), (-64, 0,   0)),
        (24, ( 10, 0, -16), ( 20, 0,  12), ( 36, 0,  0), ( 10, 0,  16), ( 20, 0,  -12), ( 36, 0,   0)),
        (30, ( -8, 0, -48), ( 14, 0,  46), ( 20, 0, 16), ( -8, 0,  86), ( 16, 0,  -84), ( 12, 0, -22)),
        (36, ( -6, 0, -46), ( 12, 0,  42), ( 22, 0, 16), ( -8, 0, 104), ( 16, 0, -100), (  8, 0, -26)),
    ]:
        rig.key("thigh.L", f, rot=tl, interp="BEZIER")
        rig.key("shin.L",  f, rot=sl, interp="BEZIER")
        rig.key("foot.L",  f, rot=fl, interp="BEZIER")
        rig.key("thigh.R", f, rot=tr, interp="BEZIER")
        rig.key("shin.R",  f, rot=sr, interp="BEZIER")
        rig.key("foot.R",  f, rot=fr, interp="BEZIER")

    # 3. Upper Spine — crouches -> stretches -> flattens into gecko S-wave on wall
    rig.key("spine.001", 1,  rot=(12, 0,  0))
    rig.key("spine.001", 18, rot=(34, 0,  0))
    rig.key("spine.001", 24, rot=(-8, 0,  0))
    rig.key("spine.001", 30, rot=( 0, 0,  8))
    rig.key("spine.001", 36, rot=( 0, 0, 14))

    rig.key("spine.003", 1,  rot=(14,  0,  0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.003", 18, rot=(32,  0,  0), scale=(1.12, 0.88, 1.12))
    rig.key("spine.003", 24, rot=(-12, 0,  0), scale=(0.88, 1.16, 0.88))
    rig.key("spine.003", 30, rot=(  0, -2,  6), scale=(1.04, 0.96, 1.04))
    rig.key("spine.003", 36, rot=(  0, -3, 10), scale=(0.98, 1.03, 0.98))

    # 4. Neck & Head — staring upward along the wall
    rig.key("spine.005", 1,  rot=(  8, 0,   0))
    rig.key("spine.005", 18, rot=(-26, 0,   0))
    rig.key("spine.005", 24, rot=(-18, 0,   0))
    rig.key("spine.005", 36, rot=( -8, 4, -14))

    rig.key("spine.006", 1,  rot=( -8, 0,   0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 18, rot=(-36, 0,   4), scale=(1.04, 1.04, 1.04))
    rig.key("spine.006", 24, rot=(-22, 0,   0), scale=(1.10, 1.10, 1.10))
    rig.key("spine.006", 36, rot=(-10, 6, -16), scale=(1.02, 1.02, 1.02))

    # 5. Arms — squat -> high reach -> flat gecko wall-cling (matches breach_climb f1 exactly!)
    rig.key("upper_arm.L", 1,  rot=( 22, 0, -56))
    rig.key("upper_arm.L", 18, rot=(-24, 0, -52))
    rig.key("upper_arm.L", 24, rot=( 22, 0,  52))
    rig.key("upper_arm.L", 30, rot=(  4, 0,  40))
    rig.key("upper_arm.L", 36, rot=(  0, 0,  34))

    rig.key("forearm.L", 1,  rot=(34, 0,  0))
    rig.key("forearm.L", 18, rot=(44, 0,  0))
    rig.key("forearm.L", 24, rot=(10, 0, 16))
    rig.key("forearm.L", 30, rot=( 4, 0, 22))
    rig.key("forearm.L", 36, rot=( 0, 0, 24))

    rig.key("hand.L", 1,  rot=( 20, 0, -10))
    rig.key("hand.L", 24, rot=( -8, 0, -10))
    rig.key("hand.L", 36, rot=( 12, 0, -12))

    rig.key("upper_arm.R", 1,  rot=( 24, 0,  56))
    rig.key("upper_arm.R", 18, rot=(-24, 0,  52))
    rig.key("upper_arm.R", 24, rot=( 22, 0, -52))
    rig.key("upper_arm.R", 30, rot=(  4, 0,  10))
    rig.key("upper_arm.R", 36, rot=(  0, 0,  24))

    rig.key("forearm.R", 1,  rot=(40, 0,   0))
    rig.key("forearm.R", 18, rot=(44, 0,   0))
    rig.key("forearm.R", 24, rot=(10, 0, -16))
    rig.key("forearm.R", 30, rot=( 4, 0, -58))
    rig.key("forearm.R", 36, rot=( 0, 0, -72))

    rig.key("hand.R", 1,  rot=( 20, 0, 10))
    rig.key("hand.R", 24, rot=( -8, 0, 10))
    rig.key("hand.R", 36, rot=( 12, 0,  8))
