"""Humanoid 4-Limb IK + Pole Target Adapter for AnimForge (Blender 5.0+).

Adds non-deforming IK targets (`IK_Foot.L/R`, `IK_Hand.L/R`) and Pole targets
(`Pole_Knee.L/R`, `Pole_Elbow.L/R`) onto standard Rigify metarigs so combat and
locomotion animations stay 100% floor-grounded with accurate strike contact.

Because all IK/Pole bones have `use_deform = False` and live inside the same
Armature, you can:
1. Keep them in `.blend` for easy interactive tweaking in Pose Mode, OR
2. Call `bake_ik_to_fk(...)` before exporting `.glb` to Godot/Unity/Unreal.
"""

import math
from typing import Dict, List, Optional, Tuple

import bpy
from mathutils import Vector

from . import blender_adapter as _blender_adapter

# Fallback Rigify specs (used only if semantic detection misses a limb)
IK_LIMB_SPECS = [
    # (target_name, pole_name, lower_role, upper_role, pole_parent_role, kind)
    ("IK_Foot.L", "Pole_Knee.L", "shin.L", "thigh.L", "IK_Foot.L", "leg"),
    ("IK_Foot.R", "Pole_Knee.R", "shin.R", "thigh.R", "IK_Foot.R", "leg"),
    ("IK_Hand.L", "Pole_Elbow.L", "forearm.L", "upper_arm.L", "chest", "arm"),
    ("IK_Hand.R", "Pole_Elbow.R", "forearm.R", "upper_arm.R", "chest", "arm"),
]


def _signed_angle_around_axis(v1: Vector, v2: Vector, axis: Vector) -> float:
    """Signed angle in radians rotating v1 -> v2 around unit `axis`."""
    a = axis.normalized()
    p1 = v1 - a * v1.dot(a)
    p2 = v2 - a * v2.dot(a)
    if p1.length < 1e-6 or p2.length < 1e-6:
        return 0.0
    p1.normalize()
    p2.normalize()
    cos_a = max(-1.0, min(1.0, p1.dot(p2)))
    sin_a = a.dot(p1.cross(p2))
    return math.atan2(sin_a, cos_a)


def _compute_pole_angle(
    upper_head: Vector,
    upper_tail: Vector,
    lower_tail: Vector,
    pole_pos: Vector,
    upper_x_axis: Vector,
) -> float:
    """Compute exact Blender IK pole_angle so the limb has zero twist in rest pose.

    In Blender's IK solver, `pole_angle` rotates the pole direction onto the
    upper bone's `+X` axis around `chain_vec` (opposite sign of `x -> pole`).
    """
    chain_vec = (lower_tail - upper_head).normalized()
    pole_dir = pole_pos - upper_head
    return _signed_angle_around_axis(pole_dir, upper_x_axis, chain_vec)


def setup_humanoid_ik(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    forward_override: Optional[str] = None,
) -> List[str]:
    """Add 4-limb IK & Pole target bones + IK constraints using CharacterFrame calibration.

    Rig-agnostic: automatically detects limb bones (Rigify/Mixamo/VRM/custom),
    places Knee poles along `+forward` and Elbow poles along `-forward`, and
    computes exact zero-twist `pole_angle` from each rig's rest pose.
    Idempotent: if IK bones already exist, updates their constraints cleanly.
    """
    if armature_obj.type != "ARMATURE":
        raise TypeError(f"Expected ARMATURE, got {armature_obj.type}")

    # Calibrate CharacterFrame before entering Edit Mode
    space = _blender_adapter.calibrate_armature_space(
        armature_obj, forward_override=forward_override
    )
    frame = space.frame
    fwd = Vector(frame.forward).normalized()
    up = Vector(frame.up).normalized()
    target_len = max(0.06, frame.height * 0.08)
    pole_len = max(0.04, frame.height * 0.05)
    knee_pole_offset = fwd * max(0.25, frame.leg_length * 0.65)
    elbow_pole_offset = (-fwd * max(0.25, frame.arm_length * 0.60)) - (up * max(0.08, frame.arm_length * 0.20))

    # Ensure armature is active & switch to EDIT mode safely
    if context.active_object is not None and context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(context.selected_objects):
        obj.select_set(False)
    armature_obj.hide_viewport = False
    armature_obj.hide_set(False)
    armature_obj.select_set(True)
    context.view_layer.objects.active = armature_obj

    bpy.ops.object.mode_set(mode="EDIT")
    ebones = armature_obj.data.edit_bones

    pole_angles: Dict[str, float] = {}
    resolved_limbs: List[Tuple[str, str, str, str]] = []
    configured: List[str] = []

    for target_name, pole_name, lower_role, upper_role, pole_parent_role, kind in IK_LIMB_SPECS:
        lower_name = space.bone_for(lower_role)
        upper_name = space.bone_for(upper_role)
        eb_lower = ebones.get(lower_name)
        eb_upper = ebones.get(upper_name)
        if eb_lower is None or eb_upper is None:
            continue

        # Target bone at the tail of shin / forearm (ankle / wrist),
        # oriented straight +Y with roll=0 so bone-local XYZ == Armature XYZ!
        eb_target = ebones.get(target_name)
        if eb_target is None:
            eb_target = ebones.new(target_name)
        eb_target.head = eb_lower.tail.copy()
        eb_target.tail = eb_lower.tail + Vector((0.0, target_len, 0.0))
        eb_target.roll = 0.0
        eb_target.parent = None
        eb_target.use_deform = False

        # Dynamic Pole bone oriented by calibrated CharacterFrame forward/up
        eb_pole = ebones.get(pole_name)
        if eb_pole is None:
            eb_pole = ebones.new(pole_name)
        knee_or_elbow = eb_lower.head.copy()
        pole_offset = knee_pole_offset if kind == "leg" else elbow_pole_offset
        eb_pole.head = knee_or_elbow + pole_offset
        eb_pole.tail = eb_pole.head + Vector((0.0, pole_len, 0.0))
        eb_pole.roll = 0.0
        parent_name = pole_parent_role if pole_parent_role.startswith("IK_") else space.bone_for(pole_parent_role)
        eb_pole.parent = ebones.get(parent_name)
        eb_pole.use_connect = False
        eb_pole.use_deform = False

        # Compute exact zero-twist pole_angle from upper bone's actual rest +X axis
        pole_angles[lower_name] = _compute_pole_angle(
            eb_upper.head,
            eb_upper.tail,
            eb_lower.tail,
            eb_pole.head,
            eb_upper.x_axis,
        )

        # For legs, create a rest-aligned helper bone parented to IK_Foot so
        # `AF_GROUND_ROT` can lock the foot sole perfectly flat to Z=0 during grounded spans
        # without altering IK_Foot's Armature-XYZ orientation.
        foot_name = ""
        flat_name = ""
        if kind == "leg":
            side = "L" if target_name.endswith(".L") else "R"
            foot_name = space.bone_for(f"foot.{side}")
            eb_foot = ebones.get(foot_name)
            if eb_foot is not None:
                flat_name = f"AF_FlatFoot.{side}"
                eb_flat = ebones.get(flat_name)
                if eb_flat is None:
                    eb_flat = ebones.new(flat_name)
                eb_flat.head = eb_foot.head.copy()
                eb_flat.tail = eb_foot.tail.copy()
                eb_flat.roll = eb_foot.roll
                eb_flat.parent = eb_target
                eb_flat.use_connect = False
                eb_flat.use_deform = False

        resolved_limbs.append((target_name, pole_name, lower_name, upper_name, foot_name, flat_name))
        configured.append(target_name)

    bpy.ops.object.mode_set(mode="POSE")
    pbones = armature_obj.pose.bones

    for target_name, pole_name, lower_name, upper_name, foot_name, flat_name in resolved_limbs:
        pb_lower = pbones.get(lower_name)
        if pb_lower is None or target_name not in configured:
            continue

        # Remove old AnimForge IK constraint if re-running
        for con in list(pb_lower.constraints):
            if con.name == "AF_IK":
                pb_lower.constraints.remove(con)

        con = pb_lower.constraints.new("IK")
        con.name = "AF_IK"
        con.target = armature_obj
        con.subtarget = target_name
        con.pole_target = armature_obj
        con.pole_subtarget = pole_name
        con.pole_angle = pole_angles.get(lower_name, 0.0)
        con.chain_count = 2
        con.use_tail = True
        con.influence = 1.0

        # Enforce 1-DOF anatomical hinge limits on elbows & knees (0..145 deg on +X, lock Y/Z)
        pb_lower.lock_ik_y = True
        pb_lower.lock_ik_z = True
        pb_lower.use_ik_limit_x = True
        pb_lower.ik_min_x = 0.0
        pb_lower.ik_max_x = math.radians(145.0)

        # Enforce anatomical ball-joint limits on hips & shoulders to prevent 180-deg pole flips
        pb_upper = armature_obj.pose.bones.get(upper_name)
        if pb_upper is not None:
            pb_upper.use_ik_limit_x = True
            pb_upper.use_ik_limit_y = True
            pb_upper.use_ik_limit_z = True
            if "thigh" in upper_name.lower() or "leg" in upper_name.lower():
                pb_upper.ik_min_x = math.radians(-125.0)
                pb_upper.ik_max_x = math.radians(55.0)
                pb_upper.ik_min_y = math.radians(-45.0)
                pb_upper.ik_max_y = math.radians(45.0)
                pb_upper.ik_min_z = math.radians(-55.0)
                pb_upper.ik_max_z = math.radians(55.0)
            else:
                pb_upper.ik_min_x = math.radians(-150.0)
                pb_upper.ik_max_x = math.radians(150.0)
                pb_upper.ik_min_y = math.radians(-75.0)
                pb_upper.ik_max_y = math.radians(85.0)
                pb_upper.ik_min_z = math.radians(-120.0)
                pb_upper.ik_max_z = math.radians(120.0)

        # Attach flat-foot ground-lock constraint on foot.L/R (driven by ContactSpans)
        if foot_name and flat_name:
            pb_foot = pbones.get(foot_name)
            if pb_foot is not None:
                for con in list(pb_foot.constraints):
                    if con.name == "AF_GROUND_ROT":
                        pb_foot.constraints.remove(con)
                fcon = pb_foot.constraints.new("COPY_ROTATION")
                fcon.name = "AF_GROUND_ROT"
                fcon.target = armature_obj
                fcon.subtarget = flat_name
                fcon.target_space = "WORLD"
                fcon.owner_space = "WORLD"
                fcon.mix_mode = "REPLACE"
                fcon.influence = 0.0

    bpy.ops.object.mode_set(mode="OBJECT")
    armature_obj.data.show_names = False
    return configured


def set_ik_influence(
    armature_obj: bpy.types.Object,
    limb_bone: str,
    frame: int,
    influence: float,
) -> None:
    """Keyframe IK influence (0.0 = pure FK, 1.0 = full IK) on `limb_bone` (`shin.L/R`, `forearm.L/R`)."""
    pb = armature_obj.pose.bones.get(limb_bone)
    if pb is None:
        return
    con = pb.constraints.get("AF_IK")
    if con is None:
        return
    con.influence = float(influence)
    con.keyframe_insert(data_path="influence", frame=int(frame))


def bake_ik_to_fk(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    frame_start: int,
    frame_end: int,
    remove_ik: bool = True,
) -> None:
    """Bake visual IK transforms onto deform bones and optionally strip temporary IK bones/constraints."""
    if context.active_object is not None and context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(context.selected_objects):
        obj.select_set(False)
    armature_obj.select_set(True)
    context.view_layer.objects.active = armature_obj

    bpy.ops.object.mode_set(mode="POSE")
    for pb in armature_obj.pose.bones:
        if hasattr(pb, "select"):
            pb.select = pb.bone.use_deform
        else:
            pb.bone.select = pb.bone.use_deform

    bpy.ops.nla.bake(
        frame_start=int(frame_start),
        frame_end=int(frame_end),
        only_selected=True,
        visual_keying=True,
        clear_constraints=remove_ik,
        use_current_action=True,
        bake_types={"POSE"},
    )

    if remove_ik:
        bpy.ops.object.mode_set(mode="EDIT")
        ebones = armature_obj.data.edit_bones
        for target_name, pole_name, _, _, _, _ in IK_LIMB_SPECS:
            for bname in (target_name, pole_name):
                eb = ebones.get(bname)
                if eb is not None:
                    ebones.remove(eb)

    bpy.ops.object.mode_set(mode="OBJECT")
