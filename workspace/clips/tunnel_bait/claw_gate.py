"""tunnel_bait — claw_gate (kotte_horror style).

Loop: 24 frames @ 24fps (1.00s).
Grounded FK: `spine` keeps rot=(0,0,0) with matched knee-bend drop so feet stay
planted while upper body lunges & slams alternating hands against the gate.
"""


def build(rig):
    rig.action("claw_gate", fps=24, frames=24, style="kotte_horror")

    frames = (1, 4, 6, 9, 13, 16, 18, 21)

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
            25,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Grounded Pelvis (`spine`) + Planted Legs
    knees = (-16, -12, -24, -20, -16, -12, -24, -20)
    drops = [
        (0.0, -0.031, -0.008),
        (0.0, -0.018, -0.005),
        (0.0, -0.069, -0.017),  # deep brace on L slam
        (0.0, -0.048, -0.012),
        (0.0, -0.031, -0.008),
        (0.0, -0.018, -0.005),
        (0.0, -0.069, -0.017),  # deep brace on R slam
        (0.0, -0.048, -0.012),
    ]
    cycle("spine", rots=[(0, 0, 0)] * 8, locs=drops)
    cycle("thigh.L", rots=[(a, 0, 0) for a in knees])
    cycle("shin.L",  rots=[(-2 * a, 0, 0) for a in knees])
    cycle("foot.L",  rots=[(a, 0, 0) for a in knees])
    cycle("thigh.R", rots=[(a, 0, 0) for a in knees])
    cycle("shin.R",  rots=[(-2 * a, 0, 0) for a in knees])
    cycle("foot.R",  rots=[(a, 0, 0) for a in knees])

    # 2. Upper Spine: lunging & twisting into gate on each slam
    cycle(
        "spine.001",
        rots=[
            (12,  8, -4),
            (6,  14, -6),
            (26, -12, 6),
            (20,  -6, 4),
            (12,  -8, 4),
            (6,  -14, 6),
            (26,  12, -6),
            (20,   6, -4),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (12,  10, -4),
            (6,   18, -8),
            (24, -18, 10),
            (18,  -8,  4),
            (12, -10,  4),
            (6,  -18,  8),
            (24,  18, -10),
            (18,   8, -4),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (0.95, 1.06, 0.95),
            (1.10, 0.90, 1.10),
            (1.02, 0.98, 1.02),
            (1.00, 1.00, 1.00),
            (0.95, 1.06, 0.95),
            (1.10, 0.90, 1.10),
            (1.02, 0.98, 1.02),
        ],
    )

    # 3. Head: whips into the bars and shakes back
    cycle(
        "spine.006",
        rots=[
            (-16, -6,  10),
            (-24, -14, 16),
            (-6,   14, -22),
            (-14,   6, -12),
            (-16,   6, -10),
            (-24,  14, -16),
            (-6,  -14,  22),
            (-14,  -6,  12),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
            (1.12, 1.12, 1.12),
            (1.02, 1.02, 1.02),
            (1.00, 1.00, 1.00),
            (1.00, 1.00, 1.00),
            (1.12, 1.12, 1.12),
            (1.02, 1.02, 1.02),
        ],
    )

    # 4. Arms: alternating frantic slam & scrape
    cycle(
        "upper_arm.L",
        rots=[
            (62,   0, -10),
            (40,  10,  28),
            (92, -16, -16),
            (68,  -8, -46),
            (58,  -4, -36),
            (66,  -6, -24),
            (74,  -8, -28),
            (64,  -4, -20),
        ],
    )
    cycle(
        "forearm.L",
        rots=[
            (68, 0, 0), (98, 0, 0), (28, 0, 0), (54, 0, 0),
            (62, 0, 0), (46, 0, 0), (40, 0, 0), (56, 0, 0),
        ],
    )
    cycle(
        "hand.L",
        rots=[
            (26, 0, -14), (-10, 0, 10), (46, 0, -24), (52, 0, -28),
            (32, 0, -16), (28, 0, -14), (36, 0, -18), (30, 0, -16),
        ],
    )

    cycle(
        "upper_arm.R",
        rots=[
            (58,   4,  36),
            (66,   6,  24),
            (74,   8,  28),
            (64,   4,  20),
            (62,   0,  10),
            (40, -10, -28),
            (92,  16,  16),
            (68,   8,  46),
        ],
    )
    cycle(
        "forearm.R",
        rots=[
            (62, 0, 0), (46, 0, 0), (40, 0, 0), (56, 0, 0),
            (68, 0, 0), (98, 0, 0), (28, 0, 0), (54, 0, 0),
        ],
    )
    cycle(
        "hand.R",
        rots=[
            (32, 0, 16), (28, 0, 14), (36, 0, 18), (30, 0, 16),
            (26, 0, 14), (-10, 0, -10), (46, 0, 24), (52, 0, 28),
        ],
    )
