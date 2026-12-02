"""Demo Clip: GibbsonTV style (Cinematic Stylized Action).

Showcases:
- Style-driven anticipation + overshoot + settle (`pose` with `style="gibbson"`)
- Secondary motion follow-through (`overlap`)
- Impact hit-recoil shake (`shake` with `decay=True`)
Bones match Rigify metarig (`spine.002`, `spine.003`, `spine.006`, `upper_arm.L/R`, `forearm.L/R`).
"""


def build(rig):
    rig.action("Demo_Gibbson_PowerPose", fps=24, frames=72, style="gibbson")

    # 1. Relaxed combat ready stance at frame 1
    rig.key("spine.002", 1, rot=(4, 0, -8))
    rig.key("spine.003", 1, rot=(6, 0, -6))
    rig.key("upper_arm.L", 1, rot=(10, 0, -28))
    rig.key("upper_arm.R", 1, rot=(15, 0, 25))
    rig.key("forearm.R", 1, rot=(-35, 0, 0))

    # 2. Dramatic wind-up & punch/power strike landing at frame 28 (auto anticipation + overshoot)
    rig.pose("spine.002", 28, rot=(14, 0, 26), transition=12)
    rig.pose("spine.003", 28, rot=(18, 0, 20), transition=12)
    rig.pose("upper_arm.R", 28, rot=(-65, 0, -15), transition=10)
    rig.pose("forearm.R", 28, rot=(-10, 0, 0), transition=10)
    rig.pose("upper_arm.L", 28, rot=(35, 0, -45), transition=12)

    # 3. Impact recoil shake right after landing (frames 30..40, decaying)
    rig.shake("spine.003", 30, 40, deg=6.0, freq=2, axis="XZ", decay=True, seed=99)

    # 4. Head follows chest with 3-frame overlap delay
    rig.overlap("spine.006", follow="spine.003", delay=3, scale=0.75)

    # 5. Slow dramatic return to guard at frame 64..72
    rig.pose("spine.002", 64, rot=(4, 0, -8), transition=14, antic=0.0, overshoot=0.08)
    rig.pose("spine.003", 64, rot=(6, 0, -6), transition=14, antic=0.0, overshoot=0.08)
    rig.pose("upper_arm.R", 64, rot=(15, 0, 25), transition=14, antic=0.0)
    rig.pose("forearm.R", 64, rot=(-35, 0, 0), transition=14, antic=0.0)
    rig.pose("upper_arm.L", 64, rot=(10, 0, -28), transition=14, antic=0.0)
