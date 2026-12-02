"""Kotte Animation style ("How to cook Ratatouille"): Smooth Hyper-Exaggerated Run.

Why this feels smooth AND hilariously Kotte:
- 16-frame seamless loop at 24fps (0.67s per 2-step cycle = 8 frames/step, frantic speed)
- 100% continuous BEZIER motion (NO mid-run CONSTANT holds that cause laggy stutter)
- Full 4-beat run mechanics per step: Contact -> Down/Squash -> Push -> Air/Stretch
- Kotte signature exaggeration: extreme forward panic lean, rubbery torso squash & stretch,
  head scale pop (1.18x) + floppy side-tilt overlap, flailing arms & high-knee legs.
- Loop-closing keyframe at frame 17 (= frame 1) so frames 1..16 loop with zero seam hitch.
"""


def build(rig):
    rig.action("Kotte_Run", fps=24, frames=16, style="kotte")

    # Helper: 8-key smooth BEZIER cycle (frames 1,3,5,7,9,11,13,15 + loop close at 17)
    def cycle(bone, rots, locs=None, scales=None):
        frames = (1, 3, 5, 7, 9, 11, 13, 15)
        for i, f in enumerate(frames):
            rig.key(
                bone,
                f,
                rot=rots[i],
                loc=locs[i] if locs else None,
                scale=scales[i] if scales else None,
                interp="BEZIER",
            )
        # Close the loop cleanly at frame 17 (= frame 1) so 1..16 plays seamlessly
        rig.key(
            bone,
            17,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # --- 1. Root / Pelvis (`spine`): hard panic lean + bouncy vertical arc + hip twist ---
    cycle(
        "spine",
        rots=[
            (26, 16, -6),    # 1  Contact A (L forward)
            (32, 12, -10),   # 3  Down/Squash A
            (28, 0, -2),     # 5  Push A
            (22, -10, 6),    # 7  Air Peak A
            (26, -16, 6),    # 9  Contact B (R forward)
            (32, -12, 10),   # 11 Down/Squash B
            (28, 0, 2),      # 13 Push B
            (22, 10, -6),    # 15 Air Peak B
        ],
        locs=[
            (0.0, 0.00, 0.0),
            (0.0, -0.09, 0.0),  # hard squash dip
            (0.0, 0.07, 0.0),   # launch
            (0.0, 0.16, 0.0),   # cartoon hang-time
            (0.0, 0.00, 0.0),
            (0.0, -0.09, 0.0),
            (0.0, 0.07, 0.0),
            (0.0, 0.16, 0.0),
        ],
    )

    # --- 2. Mid-Torso & Chest (`spine.002`, `spine.003`): counter-twist + rubbery squash/stretch ---
    cycle(
        "spine.002",
        rots=[
            (10, -14, 5),
            (16, -10, 8),
            (12, 0, 2),
            (6, 10, -5),
            (10, 14, -5),
            (16, 10, -8),
            (12, 0, -2),
            (6, -10, 5),
        ],
    )
    cycle(
        "spine.003",
        rots=[
            (10, -18, 6),
            (16, -12, 10),
            (10, 0, 2),
            (4, 12, -6),
            (10, 18, -6),
            (16, 12, -10),
            (10, 0, -2),
            (4, -12, 6),
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.12, 0.88, 1.12),  # squash on impact
            (0.92, 1.12, 0.92),  # stretch on launch
            (0.95, 1.08, 0.95),  # air hang
            (1.00, 1.00, 1.00),
            (1.12, 0.88, 1.12),
            (0.92, 1.12, 0.92),
            (0.95, 1.08, 0.95),
        ],
    )

    # --- 3. Head (`spine.006`): counter-pitched deadpan stare + floppy tilt + Kotte scale pop ---
    cycle(
        "spine.006",
        rots=[
            (-30, 4, -12),
            (-24, 8, -16),   # head lags down & tilts right on squash
            (-34, 0, -4),
            (-40, -6, 12),   # head whips back on air peak
            (-30, -4, 12),
            (-24, -8, 16),   # mirror lag
            (-34, 0, 4),
            (-40, 6, -12),
        ],
        scales=[
            (1.05, 1.05, 1.05),
            (1.16, 0.94, 1.16),  # goofy wide squash
            (0.96, 1.12, 0.96),
            (1.18, 1.18, 1.18),  # Kotte scale pop at air peak!
            (1.05, 1.05, 1.05),
            (1.16, 0.94, 1.16),
            (0.96, 1.12, 0.96),
            (1.18, 1.18, 1.18),
        ],
    )

    # --- 4. Legs (`thigh`, `shin`, `foot`): smooth, fast, high-knee cartoon sprint ---
    # Left Leg
    cycle(
        "thigh.L",
        rots=[
            (-65, 0, -3),    # 1  Contact A (forward)
            (-40, 0, -2),    # 3  Down A (under body)
            (25, 0, 2),      # 5  Push A (driving back)
            (68, 0, 5),      # 7  Air A (extended far behind)
            (45, 0, 3),      # 9  Contact B (recovering)
            (-15, 0, 0),     # 11 Down B (passing under)
            (-82, 0, -6),    # 13 Push B (extreme high knee!)
            (-78, 0, -5),    # 15 Air B (reaching forward)
        ],
    )
    cycle(
        "shin.L",
        rots=[
            (22, 0, 0),      # 1  Contact
            (55, 0, 0),      # 3  Down (knee absorbs)
            (18, 0, 0),      # 5  Push (leg straightens)
            (88, 0, 0),      # 7  Air (heel kicks up)
            (110, 0, 0),     # 9  Tight tuck behind
            (105, 0, 0),     # 11 Passing tuck
            (95, 0, 0),      # 13 High knee
            (38, 0, 0),      # 15 Unfolding to strike
        ],
    )
    cycle(
        "foot.L",
        rots=[
            (-18, 0, 0),
            (5, 0, 0),
            (35, 0, 0),
            (45, 0, 0),
            (30, 0, 0),
            (10, 0, 0),
            (-10, 0, 0),
            (-22, 0, 0),
        ],
    )

    # Right Leg (exact half-cycle offset)
    cycle(
        "thigh.R",
        rots=[
            (45, 0, -3),     # 1
            (-15, 0, 0),     # 3
            (-82, 0, 6),     # 5  extreme high knee!
            (-78, 0, 5),     # 7
            (-65, 0, 3),     # 9  Contact B
            (-40, 0, 2),     # 11 Down B
            (25, 0, -2),     # 13 Push B
            (68, 0, -5),     # 15 Air B
        ],
    )
    cycle(
        "shin.R",
        rots=[
            (110, 0, 0),
            (105, 0, 0),
            (95, 0, 0),
            (38, 0, 0),
            (22, 0, 0),
            (55, 0, 0),
            (18, 0, 0),
            (88, 0, 0),
        ],
    )
    cycle(
        "foot.R",
        rots=[
            (30, 0, 0),
            (10, 0, 0),
            (-10, 0, 0),
            (-22, 0, 0),
            (-18, 0, 0),
            (5, 0, 0),
            (35, 0, 0),
            (45, 0, 0),
        ],
    )

    # --- 5. Arms (`upper_arm`, `forearm`, `hand`): frantic cartoon flailing ---
    # Left Arm (opposite Left Leg)
    cycle(
        "upper_arm.L",
        rots=[
            (62, 10, -42),   # 1  Flung far back
            (72, 12, -35),   # 3  Max back-swing on squash
            (15, 5, -52),    # 5  Swinging forward
            (-55, -10, -38), # 7  Shooting forward
            (-82, -15, -24), # 9  Pumped way high forward!
            (-65, -10, -30), # 11 Recoil
            (-10, 0, -52),   # 13 Swinging back
            (40, 8, -48),    # 15 Reaching back
        ],
    )
    cycle(
        "forearm.L",
        rots=[
            (68, 0, 0),
            (58, 0, 0),
            (85, 0, 0),
            (105, 0, 0),
            (115, 0, 0),
            (100, 0, 0),
            (80, 0, 0),
            (72, 0, 0),
        ],
    )
    cycle(
        "hand.L",
        rots=[
            (25, 0, -18),
            (35, 0, -25),
            (0, 0, 0),
            (-28, 0, 20),
            (-35, 0, 25),
            (-18, 0, 12),
            (10, 0, -8),
            (20, 0, -15),
        ],
    )

    # Right Arm (opposite Right Leg)
    cycle(
        "upper_arm.R",
        rots=[
            (-82, 15, 24),   # 1  Pumped way high forward!
            (-65, 10, 30),   # 3
            (-10, 0, 52),    # 5
            (40, -8, 48),    # 7
            (62, -10, 42),   # 9  Flung far back
            (72, -12, 35),   # 11
            (15, -5, 52),    # 13
            (-55, 10, 38),   # 15
        ],
    )
    cycle(
        "forearm.R",
        rots=[
            (115, 0, 0),
            (100, 0, 0),
            (80, 0, 0),
            (72, 0, 0),
            (68, 0, 0),
            (58, 0, 0),
            (85, 0, 0),
            (105, 0, 0),
        ],
    )
    cycle(
        "hand.R",
        rots=[
            (-35, 0, -25),
            (-18, 0, -12),
            (10, 0, 8),
            (20, 0, 15),
            (25, 0, 18),
            (35, 0, 25),
            (0, 0, 0),
            (-28, 0, -20),
        ],
    )
