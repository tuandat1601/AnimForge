"""Demo clip for AnimForge v0.5 Character Spatial Frame + IK Anchors.

Usage in Blender:
1. Select your Armature (e.g. human_base.glb or zombie_base.blend).
2. Click 'Frame' to visualize the Character Space cage & spatial anchors.
3. Click 'Setup IK' once to attach auto-calibrated 4-limb IK & Pole targets.
4. Select this script as Clip Script -> click 'Apply Clip' -> press Space!
"""


def build(rig):
    rig.action("Demo_Spatial_IK", fps=24, frames=48, style="gibbson")

    # Clench both fists for clean combat silhouette
    rig.hand_pose("BOTH", "fist", frame=1)

    # Slight athletic hip drop (local pelvis, rot stays 0 so legs stay grounded)
    pelvis = rig.space.bone_for("pelvis") if rig.space else "spine"
    chest = rig.space.bone_for("chest") if rig.space else "spine.003"
    drop = -(rig.space.frame.height * 0.04) if rig.space else -0.07

    # Frame 1: Ready guard stance
    rig.key(pelvis, 1, rot=(0.0, 0.0, 0.0), loc=(0.0, drop, 0.0))
    rig.key(chest, 1, rot=(6.0, -8.0, 0.0))
    rig.ik_to("IK_Foot.L", 1, "FLOOR_L")
    rig.ik_to("IK_Foot.R", 1, "FLOOR_R")
    rig.ik_to("IK_Hand.L", 1, "GUARD_FACE_L")
    rig.ik_to("IK_Hand.R", 1, "GUARD_FACE_R")

    # Frame 8: Wind-up anticipation (pull right hand back, coil chest)
    rig.key(chest, 8, rot=(8.0, 18.0, 0.0))
    rig.ik_to("IK_Hand.R", 8, "HIP_R", offset=(-0.10, 0.05, 0.22))
    rig.ik_to("IK_Hand.L", 8, "GUARD_FACE_L")
    rig.ik_to("IK_Foot.L", 8, "FLOOR_L")
    rig.ik_to("IK_Foot.R", 8, "FLOOR_R")

    # Frame 14: Straight right punch to STRIKE_FWD + step left foot forward
    rig.key(chest, 14, rot=(10.0, -24.0, 0.0))
    rig.ik_to("IK_Hand.R", 14, "STRIKE_FWD")
    rig.ik_to("IK_Hand.L", 14, "GUARD_FACE_L", offset=(-0.10, -0.05, -0.02))
    rig.ik_to("IK_Foot.L", 14, "STEP_FWD_L")
    rig.ik_to("IK_Foot.R", 14, "FLOOR_R")

    # Frame 17: Brief impact hold
    rig.ik_to("IK_Hand.R", 17, "STRIKE_FWD")

    # Frame 24: Recover to guard
    rig.key(chest, 24, rot=(6.0, 12.0, 0.0))
    rig.ik_to("IK_Hand.R", 24, "GUARD_FACE_R")
    rig.ik_to("IK_Hand.L", 24, "HIP_L", offset=(-0.12, -0.05, 0.22))
    rig.ik_to("IK_Foot.L", 24, "STEP_FWD_L")
    rig.ik_to("IK_Foot.R", 24, "FLOOR_R")

    # Frame 31: Left high strike to STRIKE_HIGH
    rig.key(chest, 31, rot=(4.0, 26.0, 0.0))
    rig.ik_to("IK_Hand.L", 31, "STRIKE_HIGH")
    rig.ik_to("IK_Hand.R", 31, "GUARD_FACE_R", offset=(-0.08, 0.05, -0.02))

    # Frame 34: Brief impact hold
    rig.ik_to("IK_Hand.L", 34, "STRIKE_HIGH")

    # Frame 48: Smooth return to ready guard (clean loop)
    rig.key(pelvis, 48, rot=(0.0, 0.0, 0.0), loc=(0.0, drop, 0.0))
    rig.key(chest, 48, rot=(6.0, -8.0, 0.0))
    rig.ik_to("IK_Foot.L", 48, "FLOOR_L")
    rig.ik_to("IK_Foot.R", 48, "FLOOR_R")
    rig.ik_to("IK_Hand.L", 48, "GUARD_FACE_L")
    rig.ik_to("IK_Hand.R", 48, "GUARD_FACE_R")
