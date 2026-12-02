"""Demo Clip: Kotte Animation style (Snappy Comedy).

Showcases:
- Deadpan hold (`hold`)
- 2-frame snappy head turn & arm pop (`snap`)
- Panic chaos shake (`shake` with decay=False)
Bones match Rigify metarig (`spine.002`, `spine.003`, `spine.006`, `upper_arm.L/R`).
"""


def build(rig):
    rig.action("Demo_Kotte_Shock", fps=24, frames=72, style="kotte")

    # 1. Deadpan stillness (frames 1..18)
    rig.hold("spine.006", 1, 18, rot=(0, 0, 0))
    rig.hold("spine.003", 1, 18, rot=(0, 0, 0))
    rig.hold("upper_arm.L", 1, 18, rot=(0, 0, -35))
    rig.hold("upper_arm.R", 1, 18, rot=(0, 0, 35))

    # 2. Snappy 2-frame shock reaction (frame 20)
    rig.snap("spine.006", 20, rot=(-12, 0, 32), scale=(1.15, 1.15, 1.15), frames=2)
    rig.snap("spine.003", 20, rot=(-10, 0, 12), frames=2)
    rig.snap("upper_arm.L", 20, rot=(-20, 0, 25), frames=2)
    rig.snap("upper_arm.R", 20, rot=(-20, 0, -25), frames=2)

    # 3. Deadpan stare hold (frames 20..36)
    rig.hold("spine.006", 20, 36)
    rig.hold("spine.003", 20, 36)

    # 4. Chaos panic shake (frames 38..60)
    rig.shake("spine.006", 38, 60, deg=14.0, freq=2, axis="XYZ", seed=7)
    rig.shake("spine.003", 38, 60, deg=8.0, freq=2, axis="XZ", seed=11)
    rig.shake("upper_arm.L", 38, 60, deg=18.0, freq=2, axis="XZ", seed=13)
    rig.shake("upper_arm.R", 38, 60, deg=18.0, freq=2, axis="XZ", seed=17)

    # 5. Snap right back to deadpan neutral at 64..72
    rig.snap("spine.006", 64, rot=(0, 0, 0), scale=(1.0, 1.0, 1.0), frames=2)
    rig.snap("spine.003", 64, rot=(0, 0, 0), frames=2)
    rig.snap("upper_arm.L", 64, rot=(0, 0, -35), frames=2)
    rig.snap("upper_arm.R", 64, rot=(0, 0, 35), frames=2)
    rig.hold("spine.006", 64, 72)
