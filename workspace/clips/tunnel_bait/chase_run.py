"""tunnel_bait — chase_run (kotte_horror style).

Loop: 22 frames @ 24fps (~0.92s, in-place, tuned for ~2.8 m/s).
Grounded FK: `spine` keeps rot_x=0 & rot_z=0 (only hip yaw + low bouncy arc
grounded at contact/down frames); extreme forward lean lives on `spine.001..003`.
"""


def build(rig):
    rig.action("chase_run", fps=24, frames=22, style="kotte_horror")

    frames = (1, 4, 7, 9, 12, 15, 18, 20)

    def cycle(bone, rots, locs=None, scales=None):
        for i, f in enumerate(frames):
            rig.key(
                bone,
                f,
                rot=rots[i],
                loc=locs[i] if locs else None,
                scale=scales[i] if scales else None,
                interp="BEZIER",
            )
        rig.key(
            bone,
            23,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Pelvis (`spine`): grounded sprint bounce (no rot_x/rot_z so legs don't swing sideways!)
    cycle(
        "spine",
        rots=[
            (0,  10, 0),  # Contact L
            (0,   6, 0),  # Down/Squash L
            (0,   0, 0),  # Push L
            (0,  -6, 0),  # Air L
            (0, -10, 0),  # Contact R
            (0,  -6, 0),  # Down/Squash R
            (0,   0, 0),  # Push R
            (0,   6, 0),  # Air R
        ],
        locs=[
            (0.0, -0.065, -0.016),  # Contact (foot hits ground)
            (0.0, -0.125, -0.031),  # Down squash
            (0.0, -0.030, -0.008),  # Push off
            (0.0,  0.025,  0.006),  # Brief realistic air hop
            (0.0, -0.065, -0.016),
            (0.0, -0.125, -0.031),
            (0.0, -0.030, -0.008),
            (0.0,  0.025,  0.006),
        ],
    )

    # 2. Upper Spine (`spine.001..003`): extreme panic forward lean + counter-twist + Kotte squash/stretch
    cycle(
        "spine.001",
        rots=[
            (22, -6,  -6),
            (28, -4, -10),
            (24,  0,  -2),
            (18,  6,   6),
            (22,  6,   6),
            (28,  4,  10),
            (24,  0,   2),
            (18, -6,  -6),
        ],
    )
    cycle(
        "spine.002",
        rots=[
            (14, -10,  4),
            (18,  -6,  8),
            (14,   0,  2),
            (10,   8, -4),
            (14,  10, -4),
            (18,   6, -8),
            (14,   0, -2),
            (10,  -8,  4),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (14, -14,  6),
            (18,  -8, 10),
            (12,   0,  2),
            (8,   10, -6),
            (14,  14, -6),
            (18,   8, -10),
            (12,   0, -2),
            (8,  -10,  6),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.10, 0.90, 1.10),
            (0.93, 1.10, 0.93),
            (0.96, 1.06, 0.96),
            (1.00, 1.00, 1.00),
            (1.10, 0.90, 1.10),
            (0.93, 1.10, 0.93),
            (0.96, 1.06, 0.96),
        ],
    )

    # 3. Head (`spine.006`): counter-pitched deadpan stare locked on player + Kotte pop
    cycle(
        "spine.006",
        rots=[
            (-36,  6, -14),
            (-28, 10, -20),
            (-38,  0,  -6),
            (-44, -6,  14),
            (-36, -6,  14),
            (-28, -10, 20),
            (-38,  0,   6),
            (-44,  6, -14),
        ],
        scales=[
            (1.04, 1.04, 1.04),
            (1.12, 0.94, 1.12),
            (0.98, 1.08, 0.98),
            (1.14, 1.14, 1.14),
            (1.04, 1.04, 1.04),
            (1.12, 0.94, 1.12),
            (0.98, 1.08, 0.98),
            (1.14, 1.14, 1.14),
        ],
    )

    # 4. Legs: grounded frantic sprint (rot_z=0 for clean straight tracking)
    cycle(
        "thigh.L",
        rots=[
            (-42, 0, 0),  # Contact L
            (-26, 0, 0),  # Down L
            (16,  0, 0),  # Push L
            (46,  0, 0),  # Air L
            (32,  0, 0),  # Recover
            (-12, 0, 0),  # Passing
            (-58, 0, 0),  # High knee!
            (-50, 0, 0),  # Reach
        ],
    )
    cycle(
        "shin.L",
        rots=[
            (22, 0, 0),
            (54, 0, 0),
            (16, 0, 0),
            (72, 0, 0),
            (92, 0, 0),
            (86, 0, 0),
            (76, 0, 0),
            (30, 0, 0),
        ],
    )
    cycle(
        "foot.L",
        rots=[
            (-16, 0, 0),
            (-24, 0, 0),
            (26,  0, 0),
            (36,  0, 0),
            (24,  0, 0),
            (8,   0, 0),
            (-10, 0, 0),
            (-18, 0, 0),
        ],
    )

    cycle(
        "thigh.R",
        rots=[
            (32,  0, 0),
            (-12, 0, 0),
            (-58, 0, 0),
            (-50, 0, 0),
            (-42, 0, 0),
            (-26, 0, 0),
            (16,  0, 0),
            (46,  0, 0),
        ],
    )
    cycle(
        "shin.R",
        rots=[
            (92, 0, 0),
            (86, 0, 0),
            (76, 0, 0),
            (30, 0, 0),
            (22, 0, 0),
            (54, 0, 0),
            (16, 0, 0),
            (72, 0, 0),
        ],
    )
    cycle(
        "foot.R",
        rots=[
            (24,  0, 0),
            (8,   0, 0),
            (-10, 0, 0),
            (-18, 0, 0),
            (-16, 0, 0),
            (-24, 0, 0),
            (26,  0, 0),
            (36,  0, 0),
        ],
    )

    # 5. Arms: BOTH reaching forward & flailing wildly to grab player
    cycle(
        "upper_arm.L",
        rots=[
            (68,  -8, -28),
            (56,  -4, -36),
            (78, -12, -20),
            (88, -14, -14),
            (80, -10, -18),
            (62,  -6, -32),
            (52,  -2, -38),
            (60,  -6, -32),
        ],
    )
    cycle(
        "forearm.L",
        rots=[
            (38, 0, 0), (52, 0, 0), (30, 0, 0), (20, 0, 0),
            (28, 0, 0), (48, 0, 0), (56, 0, 0), (44, 0, 0),
        ],
    )
    cycle(
        "hand.L",
        rots=[
            (28, 0, -16), (42, 0, -24), (14, 0,  -8), (6,  0,   4),
            (20, 0, -12), (38, 0, -22), (44, 0, -26), (34, 0, -18),
        ],
    )

    cycle(
        "upper_arm.R",
        rots=[
            (80,  10, 18),
            (62,   6, 32),
            (52,   2, 38),
            (60,   6, 32),
            (68,   8, 28),
            (56,   4, 36),
            (78,  12, 20),
            (88,  14, 14),
        ],
    )
    cycle(
        "forearm.R",
        rots=[
            (28, 0, 0), (48, 0, 0), (56, 0, 0), (44, 0, 0),
            (38, 0, 0), (52, 0, 0), (30, 0, 0), (20, 0, 0),
        ],
    )
    cycle(
        "hand.R",
        rots=[
            (20, 0, 12), (38, 0, 22), (44, 0, 26), (34, 0, 18),
            (28, 0, 16), (42, 0, 24), (14, 0,  8), (6,  0, -4),
        ],
    )
