"""Sample AnimForge clip for metarig.004 (reindeer): idle breathing & sway."""


def build(rig):
    rig.action("Idle_Test", fps=24, frames=48)

    # Subtle chest breathing & head counter-nod
    rig.swing("spine.002", axis="X", deg=4.0, cycles=1)
    rig.swing("spine.003", axis="X", deg=3.0, cycles=1)
    rig.swing("spine.006", axis="X", deg=-5.0, cycles=1)

    # Relaxed arm sway from T-pose
    rig.swing("upper_arm.L", axis="Z", deg=8.0, cycles=1, base_rot=(0.0, 0.0, -55.0))
    rig.swing("upper_arm.R", axis="Z", deg=-8.0, cycles=1, base_rot=(0.0, 0.0, 55.0))
    rig.swing("forearm.L", axis="X", deg=6.0, cycles=1, base_rot=(15.0, 0.0, 0.0))
    rig.swing("forearm.R", axis="X", deg=6.0, cycles=1, base_rot=(15.0, 0.0, 0.0))
