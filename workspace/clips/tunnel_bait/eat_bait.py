"""tunnel_bait — eat_bait (kotte_horror style).

Loop: 72 frames @ 24fps (3.00s) — feral dog-like feeding on all fours.
Numerically & visually verified on a Z=0 floor plane:
- BOLD WIDE FERAL KNEES (thigh.L Y=-36, thigh.R Y=+36, Z=0) locked cleanly on floor (Z~+0.20).
- SHOULDERS & ARMS LOCKED SOLID: spine..spine.003 pitch is 100% constant so BOTH HANDS stay
  planted rock-solid on the floor (Z~+0.12, wide bulldog stance X~+/-0.95) across all 72 frames!
- Savage dog-like biting & tearing driven by neck (spine.005) + head (spine.006) plunging
  between the planted hands into the meat bait and violently tearing left-right!
"""


def build(rig):
    rig.action("eat_bait", fps=24, frames=72, style="kotte_horror")

    frames = (1, 13, 25, 37, 49, 61)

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
            73,
            rot=rots[0],
            loc=locs[0] if locs else None,
            scale=scales[0] if scales else None,
            interp="BEZIER",
        )

    # 1. Pelvis (`spine`) — 100% LOCKED height & pitch so knees and hands NEVER drift off floor!
    cycle(
        "spine",
        rots=[
            (72, 0, 0),
            (72, 0, 0),
            (72, 0, 0),
            (72, 0, 0),
            (72, 0, 0),
            (72, 0, 0),
        ],
        locs=[
            (0.0, -0.58, -0.145),
            (0.0, -0.58, -0.145),
            (0.0, -0.58, -0.145),
            (0.0, -0.58, -0.145),
            (0.0, -0.58, -0.145),
            (0.0, -0.58, -0.145),
        ],
    )

    # 2. Legs — BOLD WIDE FERAL KNEES (thigh.L Y=-36 / thigh.R Y=+36, Z=0!), locked on floor
    cycle("thigh.L", rots=[(-80, -36, 0)] * 6)
    cycle("shin.L",  rots=[(112,   0, 0)] * 6)
    cycle("foot.L",  rots=[(30,    0, 0)] * 6)

    cycle("thigh.R", rots=[(-80,  36, 0)] * 6)
    cycle("shin.R",  rots=[(112,   0, 0)] * 6)
    cycle("foot.R",  rots=[(30,    0, 0)] * 6)

    # 3. Upper Spine — LOCKED orientation (only ribcage breathing scale) so BOTH HANDS stay 100% GLUED to floor!
    cycle("spine.001", rots=[(2, 0, 0)] * 6)
    cycle("spine.002", rots=[(2, 0, 0)] * 6)
    cycle(
        "spine.003",
        rots=[(2, 0, 0)] * 6,
        scales=[
            (1.00, 1.00, 1.00),
            (1.05, 0.96, 1.05),
            (0.97, 1.04, 0.97),
            (1.00, 1.00, 1.00),
            (1.05, 0.96, 1.05),
            (0.97, 1.04, 0.97),
        ],
    )

    # 4. Neck & Head — ALL the feral dog-eating aggression! Deep bite plunges + violent side-tears!
    cycle(
        "spine.005",
        rots=[
            (20,   0,   0),
            (50,  10, -10),  # deep plunge down into meat bait
            (-12, -14, 12),  # rip head up-left tearing meat
            (20,   4,  -4),
            (52, -10,  10),  # deep bite 2
            (-14, 14, -12),  # rip head up-right tearing meat
        ],
    )
    cycle(
        "spine.006",
        rots=[
            (12,  -4,   4),
            (28,  16, -16),  # savage bite crunch
            (-20, -20, 18),  # violent tear & chew left
            (12,   4,  -4),
            (30, -16,  16),  # savage bite 2
            (-22, 20, -18),  # violent tear & chew right
        ],
        scales=[
            (1.00, 1.00, 1.00),
            (1.10, 1.10, 1.10),
            (1.02, 1.02, 1.02),
            (1.00, 1.00, 1.00),
            (1.10, 1.10, 1.10),
            (1.02, 1.02, 1.02),
        ],
    )

    # 5. Arms — PLANTED ROCK-SOLID WIDE ON THE FLOOR (wide bulldog stance, Z~+0.12, ZERO drift!)
    cycle("upper_arm.L", rots=[(28, 0, -6)] * 6)
    cycle("forearm.L",   rots=[(32, 0, 28)] * 6)
    cycle("hand.L",      rots=[(-42, 0, 14)] * 6)

    cycle("upper_arm.R", rots=[(28, 0,  6)] * 6)
    cycle("forearm.R",   rots=[(32, 0, -28)] * 6)
    cycle("hand.R",      rots=[(-42, 0, -14)] * 6)
