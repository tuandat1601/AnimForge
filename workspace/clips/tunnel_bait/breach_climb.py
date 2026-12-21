"""tunnel_bait — breach_climb (kotte_horror style).

Loop: 32 frames @ 24fps (~1.33s).
Phase 2 of barricade breach: TRUE GECKO / LIZARD wall-climb!
Visually verified from Back + Side views with a reference wall plane:
- Torso pressed FLAT parallel to wall (X=0 deg, zero hunch, zero wall clipping).
- Strong lateral S-wave spine bend (Z-axis in X-Z wall plane) driving diagonal crawl.
- Arms splayed wide & flat in the wall plane (X=-4..0 deg, never poking through wall):
  upper_arm stays wide out to sides (Z=+34..-24 L / -34..+24 R), forearm bends UP-OUTWARD
  (+24..+72 L / -24..-72 R) matching the gecko clinging silhouette!
- Legs splayed wide frog/gecko style in the wall plane: thigh splayed -46..-106 deg L /
  +46..+106 deg R, shin bent downward in the wall plane (+Z L / -Z R).
"""


def build(rig):
    rig.action("breach_climb", fps=24, frames=32, style="kotte_horror")

    frames = (1, 9, 17, 25)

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
            33,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Pelvis (`spine`) — FLAT parallel to wall (X=0), lateral S-wave tilt (Z) + sway (loc.x)
    cycle(
        "spine",
        rots=[
            (0,  3,  12),
            (0,  0,   0),
            (0, -3, -12),
            (0,  0,   0),
        ],
        locs=[
            ( 0.04, 0.02, 0.0),
            ( 0.00, 0.06, 0.0),
            (-0.04, 0.02, 0.0),
            ( 0.00, 0.06, 0.0),
        ],
    )

    # 2. Mid & Upper Spine — clean lateral S-curve in the wall plane (X=0 so never pokes wall)
    cycle(
        "spine.001",
        rots=[
            (0,  0,  14),
            (0,  0,   0),
            (0,  0, -14),
            (0,  0,   0),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (0, -3,  10),
            (0,  0,   0),
            (0,  3, -10),
            (0,  0,   0),
        ],
        scales=[
            (0.98, 1.03, 0.98),
            (1.02, 0.98, 1.02),
            (0.98, 1.03, 0.98),
            (1.02, 0.98, 1.02),
        ],
    )

    # 3. Neck & Head — counter-bend to keep head pointed UP along the wall, scanning slightly
    cycle(
        "spine.005",
        rots=[
            (-8,  4, -14),
            (-6,  0,   0),
            (-8, -4,  14),
            (-6,  0,   0),
        ],
    )
    cycle(
        "spine.006",
        rots=[
            (-10,  6, -16),
            ( -8,  0,   0),
            (-10, -6,  16),
            ( -8,  0,   0),
        ],
    )

    # 4. Arms — FLAT in the wall plane (X=0, -4 on lift), wide gecko elbows (never tucked down!)
    # L-arm: f1 HIGH reach up-left, f17 LOW wide gecko push
    cycle(
        "upper_arm.L",
        rots=[
            ( 0, 0,  34),   # f1:  wide reach UP-LEFT along wall
            ( 0, 0,   4),   # f9:  pulling down mid-stroke (flat on wall)
            ( 0, 0, -24),   # f17: pushed low-outward (wide gecko elbow!)
            (-5, 0,  10),   # f25: slight lift off wall to swing up
        ],
    )
    cycle(
        "forearm.L",
        rots=[
            (0, 0, 24),     # f1:  gentle bend up-left gripping wall
            (0, 0, 56),     # f9:  bent upward pulling body up
            (0, 0, 72),     # f17: gecko elbow angled UP-OUTWARD
            (0, 0, 46),     # f25: swinging upward
        ],
    )
    cycle(
        "hand.L",
        rots=[
            (12, 0, -12),
            (14, 0, -10),
            (12, 0,  -8),
            ( 6, 0, -10),
        ],
    )

    # R-arm: exact mirror, opposite phase (f1 LOW wide push, f17 HIGH reach up-right)
    cycle(
        "upper_arm.R",
        rots=[
            ( 0, 0,  24),   # f1:  pushed low-outward (wide gecko elbow!)
            (-5, 0, -10),   # f9:  slight lift off wall to swing up
            ( 0, 0, -34),   # f17: wide reach UP-RIGHT along wall
            ( 0, 0,  -4),   # f25: pulling down mid-stroke
        ],
    )
    cycle(
        "forearm.R",
        rots=[
            (0, 0, -72),    # f1:  gecko elbow angled UP-OUTWARD
            (0, 0, -46),    # f9:  swinging upward
            (0, 0, -24),    # f17: gentle bend up-right gripping wall
            (0, 0, -56),    # f25: bent upward pulling body up
        ],
    )
    cycle(
        "hand.R",
        rots=[
            (12, 0,  8),
            ( 6, 0, 10),
            (12, 0, 12),
            (14, 0, 10),
        ],
    )

    # 5. Legs — WIDE GECKO FROG-SPRAWL flat in the wall plane (verified clean in Back + Side views!)
    # L-leg: f1 EXTENDED push down-left, f17 TUCKED HIGH out-left
    cycle(
        "thigh.L",
        rots=[
            (-6, 0,  -46),  # f1:  extended push down-left along wall
            (-8, 0,  -78),  # f9:  lifting knee wide out-left
            (-8, 0, -104),  # f17: gecko knee tucked HIGH & WIDE out-left!
            (-8, 0,  -72),  # f25: pushing down along wall
        ],
    )
    cycle(
        "shin.L",
        rots=[
            (12, 0,  42),   # f1:  mostly extended pushing down
            (14, 0,  78),   # f9:  90-deg gecko knee
            (16, 0, 100),   # f17: sharp gecko knee bend, shin vertical along wall
            (14, 0,  72),   # f25: driving down
        ],
    )
    cycle(
        "foot.L",
        rots=[
            (22, 0,  16),
            (14, 0,  22),
            ( 8, 0,  26),
            (18, 0,  18),
        ],
    )

    # R-leg: exact mirror, opposite phase (f1 TUCKED HIGH out-right, f17 EXTENDED push)
    cycle(
        "thigh.R",
        rots=[
            (-8, 0, 104),   # f1:  gecko knee tucked HIGH & WIDE out-right!
            (-8, 0,  72),   # f9:  pushing down along wall
            (-6, 0,  46),   # f17: extended push down-right along wall
            (-8, 0,  78),   # f25: lifting knee wide out-right
        ],
    )
    cycle(
        "shin.R",
        rots=[
            (16, 0, -100),  # f1:  sharp gecko knee bend, shin vertical along wall
            (14, 0,  -72),  # f9:  driving down
            (12, 0,  -42),  # f17: mostly extended pushing down
            (14, 0,  -78),  # f25: 90-deg gecko knee
        ],
    )
    cycle(
        "foot.R",
        rots=[
            ( 8, 0, -26),
            (18, 0, -18),
            (22, 0, -16),
            (14, 0, -22),
        ],
    )
