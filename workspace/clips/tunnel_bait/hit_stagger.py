"""tunnel_bait — hit_stagger (kotte_horror style).

One-shot: 10 frames @ 24fps (~0.42s).
Grounded FK: `spine` keeps rot=(0,0,0) with matched knee buckle drop so feet stay
100% planted while upper body, head, and arms whiplash violently backward.
"""


def build(rig):
    rig.action("hit_stagger", fps=24, frames=10, style="kotte_horror")

    # 1. Grounded Pelvis (`spine`) + Planted Legs (knees buckle on hit)
    for f, a, loc in [
        (1,  -14, (0.0, -0.024, -0.006)),
        (3,  -22, (0.0, -0.058, -0.015)),  # buckle knees on impact
        (6,  -18, (0.0, -0.039, -0.010)),
        (10, -14, (0.0, -0.024, -0.006)),
    ]:
        rig.key("spine", f, rot=(0, 0, 0), loc=loc)
        rig.key("thigh.L", f, rot=(a, 0, 0))
        rig.key("shin.L",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.L",  f, rot=(a, 0, 0))
        rig.key("thigh.R", f, rot=(a, 0, 0))
        rig.key("shin.R",  f, rot=(-2 * a, 0, 0))
        rig.key("foot.R",  f, rot=(a, 0, 0))

    # 2. Upper Spine: instant 2f whiplash snap back
    rig.key("spine.001", 1,  rot=(12,   0,   0))
    rig.snap("spine.001", 3, rot=(-22, 18, -14), frames=2)
    rig.key("spine.001", 6,  rot=(-8,  10,  -8))
    rig.key("spine.001", 10, rot=(12,   0,   0))

    rig.key("spine.003", 1,  rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.snap("spine.003", 3, rot=(-26, 22, -16), scale=(0.90, 1.14, 0.90), frames=2)
    rig.key("spine.003", 6,  rot=(-8,  10,  -8), scale=(1.08, 0.93, 1.08))
    rig.key("spine.003", 10, rot=(14,   0,   0), scale=(1.00, 1.00, 1.00))

    # 3. Head: huge whiplash snap back + Kotte pop + mini-rattle
    rig.key("spine.006", 1,  rot=(-12,   0,   0), scale=(1.00, 1.00, 1.00))
    rig.snap("spine.006", 3, rot=(-48, -24,  34), scale=(1.18, 1.18, 1.18), frames=2)
    rig.shake("spine.006", 3, 7, deg=10.0, freq=1, axis="XZ", seed=41, decay=True)
    rig.key("spine.006", 10, rot=(-12,   0,   0), scale=(1.00, 1.00, 1.00))

    # 4. Arms: flung wide & upward in startled ragdoll flail
    rig.key("upper_arm.L", 1,  rot=(28,   6, -54))
    rig.snap("upper_arm.L", 3, rot=(-24, -18,  22), frames=2)
    rig.key("upper_arm.L", 6,  rot=(8,   -6, -24))
    rig.key("upper_arm.L", 10, rot=(28,   6, -54))

    rig.key("forearm.L", 1,  rot=(38, 0, 0))
    rig.snap("forearm.L", 3, rot=(14, 0, 0), frames=2)
    rig.key("forearm.L", 7,  rot=(64, 0, 0))
    rig.key("forearm.L", 10, rot=(38, 0, 0))

    rig.key("upper_arm.R", 1,  rot=(30,  -6,  56))
    rig.snap("upper_arm.R", 3, rot=(-18,  20, -18), frames=2)
    rig.key("upper_arm.R", 6,  rot=(12,    6,  28))
    rig.key("upper_arm.R", 10, rot=(30,  -6,  56))

    rig.key("forearm.R", 1,  rot=(56, 0, 0))
    rig.snap("forearm.R", 3, rot=(18, 0, 0), frames=2)
    rig.key("forearm.R", 7,  rot=(74, 0, 0))
    rig.key("forearm.R", 10, rot=(56, 0, 0))
