"""tunnel_bait — idle_shamble (kotte_horror style).

Loop: 64 frames @ 24fps (~2.67s).
Grounded FK: `spine` keeps rot=(0,0,0) so feet stay 100% planted on the floor!
All hunch, creepy sway, and twitching live on `spine.001..006` and arms.
"""


def build(rig):
    rig.action("idle_shamble", fps=24, frames=64, style="kotte_horror")

    # 1. Grounded Pelvis (`spine`) + Planted Legs (zero foot sliding / floating!)
    # Mild knee bend: thigh=-14, shin=+28, foot=-14 -> spine drop ~ -0.024
    # Deep knee bend: thigh=-18, shin=+36, foot=-18 -> spine drop ~ -0.039
    stance_keys = [
        (1,  -14, (0.0, -0.024, -0.006)),
        (17, -18, (0.0, -0.039, -0.010)),
        (33, -13, (0.0, -0.021, -0.005)),
        (49, -17, (0.0, -0.035, -0.009)),
        (65, -14, (0.0, -0.024, -0.006)),
    ]
    for f, a, loc in stance_keys:
        rig.key("spine", f, rot=(0, 0, 0), loc=loc, interp="BEZIER")
        rig.key("thigh.L", f, rot=(a, 0, 0), interp="BEZIER")
        rig.key("shin.L",  f, rot=(-2 * a, 0, 0), interp="BEZIER")
        rig.key("foot.L",  f, rot=(a, 0, 0), interp="BEZIER")
        rig.key("thigh.R", f, rot=(a, 0, 0), interp="BEZIER")
        rig.key("shin.R",  f, rot=(-2 * a, 0, 0), interp="BEZIER")
        rig.key("foot.R",  f, rot=(a, 0, 0), interp="BEZIER")

    # 2. Upper Spine (`spine.001`, `spine.002`, `spine.003`): hunched, lopsided creepy sway
    for f, r1, r2, r3, sc3 in [
        (1,  (10, -4,  5), (14, -4,  5), (16, -4,  6), (1.00, 1.00, 1.00)),
        (17, (14,  5, -6), (18,  5, -6), (20,  6, -7), (1.04, 0.96, 1.04)),
        (33, (9,  -5,  6), (12, -5,  7), (14, -6,  8), (0.98, 1.03, 0.98)),
        (49, (13,  4, -4), (17,  4, -5), (19,  5, -5), (1.03, 0.97, 1.03)),
        (65, (10, -4,  5), (14, -4,  5), (16, -4,  6), (1.00, 1.00, 1.00)),
    ]:
        rig.key("spine.001", f, rot=r1, interp="BEZIER")
        rig.key("spine.002", f, rot=r2, interp="BEZIER")
        rig.key("spine.003", f, rot=r3, scale=sc3, interp="BEZIER")

    # 3. Neck & Head (`spine.005`, `spine.006`): Kotte-Horror signature sudden twitch & stare!
    rig.key("spine.005", 1,  rot=(14, 0, -8))
    rig.key("spine.005", 22, rot=(18, 4, -12))
    rig.snap("spine.005", 24, rot=(2, -12, 22), frames=2)
    rig.hold("spine.005", 24, 38)
    rig.snap("spine.005", 41, rot=(16, 2, -10), frames=3)
    rig.key("spine.005", 65, rot=(14, 0, -8))

    rig.key("spine.006", 1,  rot=(16, -6, -16), scale=(1.0, 1.0, 1.0))
    rig.key("spine.006", 22, rot=(20,  4, -20), scale=(1.0, 1.0, 1.0))
    rig.snap("spine.006", 24, rot=(-18, 10, 34), scale=(1.08, 1.08, 1.08), frames=2)
    rig.hold("spine.006", 24, 34)
    rig.shake("spine.006", 34, 42, deg=7.0, freq=2, axis="XZ", seed=19, decay=True)
    rig.snap("spine.006", 45, rot=(18, -4, -14), scale=(1.0, 1.0, 1.0), frames=3)
    rig.key("spine.006", 65, rot=(16, -6, -16), scale=(1.0, 1.0, 1.0))

    # 4. Shoulders: asymmetric hunch
    for f, sl, sr in [
        (1,  (4, 0,  8),  (-4, 0, -6)),
        (33, (8, 0, 12),  (-6, 0, -10)),
        (65, (4, 0,  8),  (-4, 0, -6)),
    ]:
        rig.key("shoulder.L", f, rot=sl)
        rig.key("shoulder.R", f, rot=sr)

    # 5. Arms: hanging down & slightly forward, twitching during head snap
    rig.key("upper_arm.L", 1,  rot=(22,  8, -64))
    rig.key("upper_arm.L", 22, rot=(26, 10, -60))
    rig.snap("upper_arm.L", 25, rot=(34, 4, -52), frames=2)
    rig.key("upper_arm.L", 44, rot=(20,  6, -66))
    rig.key("upper_arm.L", 65, rot=(22,  8, -64))

    rig.key("forearm.L", 1,  rot=(34, 0, 0))
    rig.key("forearm.L", 24, rot=(46, 0, 0))
    rig.key("forearm.L", 44, rot=(28, 0, 0))
    rig.key("forearm.L", 65, rot=(34, 0, 0))

    rig.key("hand.L", 1,  rot=(22, 0, -14))
    rig.key("hand.L", 25, rot=(36, 0, -22))
    rig.key("hand.L", 65, rot=(22, 0, -14))

    rig.key("upper_arm.R", 1,  rot=(30, -8, 58))
    rig.key("upper_arm.R", 22, rot=(26, -6, 62))
    rig.snap("upper_arm.R", 25, rot=(40, -12, 48), frames=2)
    rig.key("upper_arm.R", 46, rot=(28, -8, 60))
    rig.key("upper_arm.R", 65, rot=(30, -8, 58))

    rig.key("forearm.R", 1,  rot=(62, 0, 0))
    rig.key("forearm.R", 25, rot=(78, 0, 0))
    rig.key("forearm.R", 48, rot=(56, 0, 0))
    rig.key("forearm.R", 65, rot=(62, 0, 0))

    rig.key("hand.R", 1,  rot=(28, 0, 16))
    rig.key("hand.R", 26, rot=(42, 0, 24))
    rig.key("hand.R", 65, rot=(28, 0, 16))
