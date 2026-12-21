"""tunnel_bait — breach_land (kotte_horror style).

One-shot: 32 frames @ 24fps (~1.33s).
Phase 3 of barricade breach:
- f1..f7   (0.29s): Dropping down with WIDE legs and hands reaching forward-down.
- f8..f15  (0.33s): Heavy four-point landing (wide splayed knees, both hands slamming floor IN FRONT).
- f16..f32 (0.71s): Pushing off the floor into wide ready-to-chase stance.
"""


def build(rig):
    rig.action("breach_land", fps=24, frames=32, style="kotte_horror")

    # 1. Pelvis (`spine`) — drop -> heavy wide crouch impact -> push up to standing
    rig.key("spine", 1,  rot=(20, 0,  0), loc=(0.0,  0.140,  0.035), interp="BEZIER")
    rig.key("spine", 7,  rot=(32, 0,  0), loc=(0.0, -0.200, -0.050), interp="BEZIER")
    rig.key("spine", 10, rot=(44, 0, -3), loc=(0.0, -0.440, -0.110), interp="BEZIER")
    rig.key("spine", 15, rot=(40, 0,  3), loc=(0.0, -0.400, -0.100), interp="BEZIER")
    rig.key("spine", 23, rot=(16, 0,  0), loc=(0.0, -0.200, -0.050), interp="BEZIER")
    rig.key("spine", 32, rot=(0,  0,  0), loc=(0.0, -0.024, -0.006), interp="BEZIER")

    # 2. Legs — WIDE athletic stance throughout (thigh.L -Z, thigh.R +Z)
    for f, tl, sl, fl, tr, sr, fr in [
        (1,  (-30, 0, -14), (58,  0, 0), (14,  0, 0), (-26, 0, 14), (52,  0, 0), (16,  0, 0)),
        (7,  (-48, 0, -18), (92,  0, 0), (-24, 0, 0), (-46, 0, 18), (88,  0, 0), (-22, 0, 0)),
        (10, (-74, 0, -26), (132, 0, 0), (-58, 0, 0), (-72, 0, 26), (128, 0, 0), (-56, 0, 0)),
        (15, (-68, 0, -24), (124, 0, 0), (-54, 0, 0), (-66, 0, 24), (120, 0, 0), (-52, 0, 0)),
        (23, (-38, 0, -14), (76,  0, 0), (-38, 0, 0), (-36, 0, 14), (72,  0, 0), (-36, 0, 0)),
        (32, (-14, 0,  -8), (28,  0, 0), (-14, 0, 0), (-14, 0,  8), (28,  0, 0), (-14, 0, 0)),
    ]:
        rig.key("thigh.L", f, rot=tl, interp="BEZIER")
        rig.key("shin.L",  f, rot=sl, interp="BEZIER")
        rig.key("foot.L",  f, rot=fl, interp="BEZIER")
        rig.key("thigh.R", f, rot=tr, interp="BEZIER")
        rig.key("shin.R",  f, rot=sr, interp="BEZIER")
        rig.key("foot.R",  f, rot=fr, interp="BEZIER")

    # 3. Upper Spine
    rig.key("spine.001", 1,  rot=(10, 0,  0))
    rig.key("spine.001", 10, rot=(28, 0, -4))
    rig.key("spine.001", 15, rot=(24, 0,  3))
    rig.key("spine.001", 23, rot=(18, 0,  0))
    rig.key("spine.001", 32, rot=(12, 0,  0))

    rig.key("spine.003", 1,  rot=(8,  0,  0), scale=(0.95, 1.07, 0.95))
    rig.key("spine.003", 10, rot=(24, 0, -6), scale=(1.16, 0.84, 1.16))
    rig.key("spine.003", 15, rot=(20, 0,  4), scale=(1.06, 0.94, 1.06))
    rig.key("spine.003", 23, rot=(16, 0,  0), scale=(1.02, 0.98, 1.02))
    rig.key("spine.003", 32, rot=(14, 0,  0), scale=(1.00, 1.00, 1.00))

    # 4. Neck & Head — dips slightly on impact then snaps up glaring at player
    rig.key("spine.005", 1,  rot=(-8,  0,  0))
    rig.key("spine.005", 10, rot=(-4,  0, -6))
    rig.snap("spine.005", 16, rot=(-28, 0, 8), frames=2)
    rig.key("spine.005", 32, rot=(10,  0,  0))

    rig.key("spine.006", 1,  rot=(-10, 0,   0), scale=(1.00, 1.00, 1.00))
    rig.key("spine.006", 10, rot=(-6,  0, -10), scale=(1.08, 1.08, 1.08))
    rig.snap("spine.006", 16, rot=(-36, 6,  14), scale=(1.16, 1.16, 1.16), frames=2)
    rig.key("spine.006", 25, rot=(-16, 0,   4), scale=(1.02, 1.02, 1.02))
    rig.key("spine.006", 32, rot=(-10, 0,   0), scale=(1.00, 1.00, 1.00))

    # 5. Arms — Y=0! Reaching forward-down to slam palms on floor IN FRONT of knees
    rig.key("upper_arm.L", 1,  rot=(56, 0, -24))
    rig.key("upper_arm.L", 10, rot=(74, 0, -34))  # hands planted wide on floor in front
    rig.key("upper_arm.L", 16, rot=(68, 0, -38))  # pushing off floor
    rig.key("upper_arm.L", 24, rot=(38, 0, -48))
    rig.key("upper_arm.L", 32, rot=(26, 0, -54))

    rig.key("forearm.L", 1,  rot=(22, 0, 0))
    rig.key("forearm.L", 10, rot=(24, 0, 0))
    rig.key("forearm.L", 16, rot=(14, 0, 0))
    rig.key("forearm.L", 24, rot=(40, 0, 0))
    rig.key("forearm.L", 32, rot=(36, 0, 0))

    rig.key("hand.L", 1,  rot=(-22, 0,  10))
    rig.key("hand.L", 10, rot=(-54, 0,  14))
    rig.key("hand.L", 16, rot=(-44, 0,  12))
    rig.key("hand.L", 32, rot=(20,  0, -12))

    rig.key("upper_arm.R", 1,  rot=(56, 0, 24))
    rig.key("upper_arm.R", 10, rot=(74, 0, 34))
    rig.key("upper_arm.R", 16, rot=(68, 0, 38))
    rig.key("upper_arm.R", 24, rot=(38, 0, 48))
    rig.key("upper_arm.R", 32, rot=(28, 0, 56))

    rig.key("forearm.R", 1,  rot=(22, 0, 0))
    rig.key("forearm.R", 10, rot=(24, 0, 0))
    rig.key("forearm.R", 16, rot=(14, 0, 0))
    rig.key("forearm.R", 24, rot=(40, 0, 0))
    rig.key("forearm.R", 32, rot=(44, 0, 0))

    rig.key("hand.R", 1,  rot=(-22, 0, -10))
    rig.key("hand.R", 10, rot=(-54, 0, -14))
    rig.key("hand.R", 16, rot=(-44, 0, -12))
    rig.key("hand.R", 32, rot=(22,  0,  14))
