"""tunnel_bait — walk_shamble (kotte_horror style).

Loop: 36 frames @ 24fps (1.50s, in-place, tuned for ~0.85 m/s).
Grounded FK: `spine` keeps rot_x=0 & rot_z=0 so legs move cleanly forward/back
without sideways flailing; vertical `spine` loc matches stance-leg knee bend
so the planted foot stays firmly on the ground.
"""


def build(rig):
    rig.action("walk_shamble", fps=24, frames=36, style="kotte_horror")

    frames = (1, 6, 10, 15, 19, 24, 28, 33)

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
            37,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Pelvis (`spine`): subtle yaw twist only (rot_x=0, rot_z=0!) + grounded vertical dip
    cycle(
        "spine",
        rots=[
            (0,   6, 0),   # 1  L contact
            (0,   4, 0),   # 6  L heavy limp dip
            (0,   0, 0),   # 10 L push
            (0,  -5, 0),   # 15 Passing (R drags forward)
            (0,  -7, 0),   # 19 R weak plant
            (0,  -4, 0),   # 24 R dip
            (0,   2, 0),   # 28 Recovering to L
            (0,   5, 0),   # 33 L reach
        ],
        locs=[
            (0.0, -0.055, -0.014),  # L contact
            (0.0, -0.105, -0.026),  # Heavy limp squash (L knee bent)
            (0.0, -0.035, -0.009),  # L push
            (0.0, -0.025, -0.006),  # Passing
            (0.0, -0.045, -0.011),  # R weak plant
            (0.0, -0.075, -0.019),  # R dip
            (0.0, -0.035, -0.009),  # Push
            (0.0, -0.045, -0.011),  # Reach
        ],
    )

    # 2. Upper Spine (`spine.001..003`): ALL forward hunch & lopsided limp lean live here!
    cycle(
        "spine.001",
        rots=[
            (16, -4, -8),
            (22, -2, -14),
            (18,  0, -8),
            (14,  4,  2),
            (16,  6,  6),
            (20,  4,  2),
            (15,  0, -4),
            (14, -4, -6),
        ],
    )
    cycle(
        "spine.002",
        rots=[
            (14, -6,  6),
            (18, -4, 10),
            (14,  2,  4),
            (12,  6, -4),
            (14,  8, -6),
            (18,  4, -4),
            (12, -2,  2),
            (12, -4,  4),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (14, -8,  8),
            (20, -4, 12),
            (14,  2,  6),
            (12,  8, -4),
            (14, 10, -8),
            (18,  6, -6),
            (12, -2,  4),
            (12, -6,  6),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.07, 0.93, 1.07),
            (0.96, 1.05, 0.96),
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
            (1.04, 0.96, 1.04),
            (0.98, 1.02, 0.98),
            (1.00, 1.00, 1.00),
        ],
    )

    # 3. Head (`spine.006`): floppy lag + creepy crooked tilt
    cycle(
        "spine.006",
        rots=[
            (-16,  6, -18),
            (-8,  12, -26),
            (-20,  2, -14),
            (-24, -8,  -8),
            (-18, -10,  6),
            (-10, -4,  10),
            (-18,  2, -10),
            (-22,  6, -16),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.08, 0.95, 1.08),
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
            (1.05, 0.97, 1.05),
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
        ],
    )

    # 4. Legs: clean forward/back stride (rot_z=0 so zero sideways kicking!)
    # Left leg: strong heavy step
    cycle(
        "thigh.L",
        rots=[
            (-26, 0, 0),  # 1  Contact forward
            (-18, 0, 0),  # 6  Absorb weight
            (8,   0, 0),  # 10 Push back
            (22,  0, 0),  # 15 Extended back
            (12,  0, 0),  # 19 Lift off
            (-10, 0, 0),  # 24 Passing
            (-32, 0, 0),  # 28 High swing
            (-28, 0, 0),  # 33 Reach
        ],
    )
    cycle(
        "shin.L",
        rots=[
            (16, 0, 0),
            (46, 0, 0),   # Absorbs heavy limp
            (16, 0, 0),
            (30, 0, 0),
            (54, 0, 0),
            (50, 0, 0),
            (40, 0, 0),
            (18, 0, 0),
        ],
    )
    cycle(
        "foot.L",
        rots=[
            (-12, 0, 0),
            (-22, 0, 0),  # Flat on ground while knee bent
            (12,  0, 0),
            (20,  0, 0),
            (14,  0, 0),
            (4,   0, 0),
            (-8,  0, 0),
            (-14, 0, 0),
        ],
    )

    # Right leg: stiff dragging limp (subtle drag, stays grounded!)
    cycle(
        "thigh.R",
        rots=[
            (20,  0, 2),  # 1  Trailing behind
            (26,  0, 3),  # 6  Dragging during L squash
            (14,  0, 3),  # 10 Starting forward drag
            (-4,  0, 4),  # 15 Dragging forward
            (-16, 0, 2),  # 19 Weak plant
            (-10, 0, 2),  # 24 Weight shift
            (6,   0, 2),  # 28 Push weakly
            (16,  0, 2),  # 33 Dragging back
        ],
    )
    cycle(
        "shin.R",
        rots=[
            (14, 0, 0),
            (20, 0, 0),
            (24, 0, 0),
            (20, 0, 0),
            (18, 0, 0),
            (30, 0, 0),
            (14, 0, 0),
            (14, 0, 0),
        ],
    )
    cycle(
        "foot.R",
        rots=[
            (18, 0, 0),
            (22, 0, 0),
            (20, 0, 0),
            (12, 0, 0),
            (-4, 0, 0),
            (-14, 0, 0),
            (8,  0, 0),
            (14, 0, 0),
        ],
    )

    # 5. Arms: floppy zombie reach
    cycle(
        "upper_arm.L",
        rots=[
            (24,  6, -54),
            (18,  8, -58),
            (32,  4, -50),
            (46,  0, -44),
            (54, -4, -40),
            (44,  0, -46),
            (34,  4, -52),
            (28,  6, -54),
        ],
    )
    cycle(
        "forearm.L",
        rots=[
            (32, 0, 0), (42, 0, 0), (38, 0, 0), (26, 0, 0),
            (22, 0, 0), (30, 0, 0), (36, 0, 0), (34, 0, 0),
        ],
    )
    cycle(
        "hand.L",
        rots=[
            (24, 0, -18), (34, 0, -24), (20, 0, -14), (12, 0, -10),
            (16, 0, -12), (26, 0, -20), (30, 0, -22), (26, 0, -18),
        ],
    )

    cycle(
        "upper_arm.R",
        rots=[
            (52, -10, 42),
            (60, -12, 38),
            (48,  -8, 46),
            (34,  -4, 52),
            (28,  -4, 56),
            (36,  -6, 52),
            (44,  -8, 48),
            (50, -10, 44),
        ],
    )
    cycle(
        "forearm.R",
        rots=[
            (68, 0, 0), (76, 0, 0), (64, 0, 0), (52, 0, 0),
            (48, 0, 0), (58, 0, 0), (66, 0, 0), (70, 0, 0),
        ],
    )
    cycle(
        "hand.R",
        rots=[
            (32, 0, 18), (40, 0, 24), (28, 0, 16), (18, 0, 12),
            (22, 0, 14), (30, 0, 18), (34, 0, 20), (32, 0, 18),
        ],
    )
