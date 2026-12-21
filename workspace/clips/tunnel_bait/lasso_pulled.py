"""tunnel_bait — lasso_pulled (kotte_horror style).

Loop: 20 frames @ 24fps (~0.83s).
Zombie is snared around the neck by the lasso pole and dragged toward the killbox:
heels dig in resisting the pull, torso leans back choking/thrashing left-right,
both hands claw frantically at the noose around its neck.
"""


def build(rig):
    rig.action("lasso_pulled", fps=24, frames=20, style="kotte_horror")

    frames = (1, 6, 11, 16)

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
            21,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Grounded Pelvis (`spine`) + Heels-dug-in struggling legs
    cycle(
        "spine",
        rots=[(0, 0, 0)] * 4,
        locs=[
            (0.0, -0.072, -0.018),
            (0.0, -0.094, -0.024),
            (0.0, -0.072, -0.018),
            (0.0, -0.094, -0.024),
        ],
    )
    # Alternating heel-brace shuffle as feet drag across the floor
    cycle("thigh.L", rots=[(-30, 0, 4), (-18, 0, 2), (-22, 0, 2), (-32, 0, 5)])
    cycle("shin.L",  rots=[(56, 0, 0),  (42, 0, 0),  (48, 0, 0),  (60, 0, 0)])
    cycle("foot.L",  rots=[(-26, 0, 0), (-24, 0, 0), (-26, 0, 0), (-28, 0, 0)])

    cycle("thigh.R", rots=[(-22, 0, -2), (-32, 0, -5), (-30, 0, -4), (-18, 0, -2)])
    cycle("shin.R",  rots=[(48, 0, 0),   (60, 0, 0),   (56, 0, 0),   (42, 0, 0)])
    cycle("foot.R",  rots=[(-26, 0, 0),  (-28, 0, 0),  (-26, 0, 0),  (-24, 0, 0)])

    # 2. Upper Spine: arched backward resisting neck pull, thrashing side to side
    cycle(
        "spine.001",
        rots=[
            (-16,  10, -8),
            (-22,  -6,  6),
            (-16, -10,  8),
            (-22,   6, -6),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (-20,  14, -10),
            (-26,  -8,   8),
            (-20, -14,  10),
            (-26,   8,  -8),
        ],
        scales=[
            (0.95, 1.07, 0.95),
            (1.06, 0.94, 1.06),
            (0.95, 1.07, 0.95),
            (1.06, 0.94, 1.06),
        ],
    )

    # 3. Neck & Head: yanked back choking, violent thrash
    cycle(
        "spine.005",
        rots=[
            (-22,  10, -12),
            (-30, -12,  14),
            (-22, -10,  12),
            (-30,  12, -14),
        ],
    )
    cycle(
        "spine.006",
        rots=[
            (-34, -14,  18),
            (-42,  16, -22),
            (-34,  14, -18),
            (-42, -16,  22),
        ],
        scales=[
            (1.08, 1.08, 1.08),
            (1.14, 1.14, 1.14),
            (1.08, 1.08, 1.08),
            (1.14, 1.14, 1.14),
        ],
    )

    # 4. Both Arms: raised high & bent sharply inward, clawing at the noose around neck
    cycle(
        "upper_arm.L",
        rots=[
            (84,  18, -22),
            (96,  24, -14),
            (78,  14, -28),
            (92,  22, -16),
        ],
    )
    cycle("forearm.L", rots=[(112, 0, 0), (124, 0, 0), (104, 0, 0), (120, 0, 0)])
    cycle("hand.L",    rots=[(44, 0, -24), (56, 0, -30), (36, 0, -18), (52, 0, -28)])

    cycle(
        "upper_arm.R",
        rots=[
            (78, -14,  28),
            (92, -22,  16),
            (84, -18,  22),
            (96, -24,  14),
        ],
    )
    cycle("forearm.R", rots=[(104, 0, 0), (120, 0, 0), (112, 0, 0), (124, 0, 0)])
    cycle("hand.R",    rots=[(36, 0,  18), (52, 0,  28), (44, 0,  24), (56, 0,  30)])
