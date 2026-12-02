"""Blender 5.1+ Adapter for AnimForge.

This is the ONLY module that interacts with Blender's animation & armature APIs
(including Blender 5.0+ Slotted Actions). When Blender updates in the future,
API adjustments are isolated to this file.
"""

import importlib.util
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
from bpy_extras import anim_utils
from mathutils import Euler

from .core.dsl import Rig
from .core.ir import AnimClip


def get_active_armature(context: bpy.types.Context) -> Optional[bpy.types.Object]:
    """Return the active Armature object, or parent Armature if a child mesh is active."""
    obj = context.active_object
    if obj is None:
        return None
    if obj.type == "ARMATURE":
        return obj
    if obj.parent is not None and obj.parent.type == "ARMATURE":
        return obj.parent
    return None


def export_rig_profile(armature_obj: bpy.types.Object, out_path: Path) -> Path:
    """Export a compact JSON profile of the armature's bones for AI consumption."""
    bones_data: List[Dict[str, object]] = []
    for pbone in armature_obj.pose.bones:
        rest_bone = pbone.bone
        vec = rest_bone.tail_local - rest_bone.head_local
        length = vec.length
        if length > 1e-6:
            vn = vec / length
            rest_dir = [round(vn.x, 2), round(vn.y, 2), round(vn.z, 2)]
        else:
            rest_dir = [0.0, 0.0, 0.0]

        bones_data.append(
            {
                "name": pbone.name,
                "parent": pbone.parent.name if pbone.parent else None,
                "rot_mode": pbone.rotation_mode,
                "rest_dir": rest_dir,
            }
        )

    profile = {
        "armature": armature_obj.name,
        "bone_count": len(bones_data),
        "bones": bones_data,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return out_path


def load_clip_from_file(script_path: Path) -> AnimClip:
    """Load and execute a clip Python script defining `build(rig)`."""
    if not script_path.exists():
        raise FileNotFoundError(f"Clip script not found: {script_path}")

    spec = importlib.util.spec_from_file_location("animforge_user_clip", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load clip script: {script_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    build_fn = getattr(module, "build", None)
    if not callable(build_fn):
        raise AttributeError(f"Clip script '{script_path.name}' must define `def build(rig):`")

    rig = Rig()
    build_fn(rig)
    return rig.clip


def _ensure_action_and_slot(
    armature_obj: bpy.types.Object,
    action_name: str,
) -> Tuple[bpy.types.Action, object]:
    """Create or reuse a Blender 5.0+ Slotted Action and assign an OBJECT slot."""
    if armature_obj.animation_data is None:
        armature_obj.animation_data_create()

    action = bpy.data.actions.get(action_name)
    if action is None:
        action = bpy.data.actions.new(name=action_name)

    armature_obj.animation_data.action = action

    # Find or create an OBJECT slot on this action
    slot = None
    for existing in action.slots:
        if existing.target_id_type == "OBJECT":
            slot = existing
            break
    if slot is None:
        slot = action.slots.new(id_type="OBJECT", name=armature_obj.name)

    armature_obj.animation_data.action_slot = slot
    return action, slot


def _clear_slot_fcurves(action: bpy.types.Action, slot: object) -> None:
    """Remove existing F-Curves for the given slot so re-applying is clean."""
    channelbag = anim_utils.action_get_channelbag_for_slot(action, slot)
    if channelbag is not None:
        channelbag.fcurves.clear()


def _apply_interpolation(action: bpy.types.Action, slot: object, clip: AnimClip) -> None:
    """Apply keyframe interpolation modes stored in the clip onto generated F-Curves."""
    channelbag = anim_utils.action_get_channelbag_for_slot(action, slot)
    if channelbag is None:
        return

    # Map (bone_name, frame) -> interpolation mode
    interp_map: Dict[Tuple[str, int], str] = {}
    for bone_name, track in clip.tracks.items():
        for kf in track.keyframes:
            interp_map[(bone_name, kf.frame)] = kf.interp

    for fcurve in channelbag.fcurves:
        # data_path looks like: pose.bones["Spine"].rotation_quaternion
        if not fcurve.data_path.startswith('pose.bones["'):
            continue
        bone_name = fcurve.data_path.split('pose.bones["', 1)[1].split('"]', 1)[0]
        for kp in fcurve.keyframe_points:
            frame = int(round(kp.co.x))
            mode = interp_map.get((bone_name, frame))
            if mode in {"BEZIER", "LINEAR", "CONSTANT"}:
                kp.interpolation = mode


def reset_armature_pose(armature_obj: bpy.types.Object) -> None:
    """Reset all pose bones to rest transforms so unkeyed bones don't carry stale poses."""
    for pbone in armature_obj.pose.bones:
        pbone.location = (0.0, 0.0, 0.0)
        pbone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pbone.rotation_euler = (0.0, 0.0, 0.0)
        pbone.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        pbone.scale = (1.0, 1.0, 1.0)


def apply_clip_to_armature(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    clip: AnimClip,
    reset_pose: bool = True,
) -> Tuple[List[str], List[str]]:
    """Apply an AnimClip to the target Armature using Blender 5.1 Slotted Actions.

    Returns (applied_bones, missing_bones).
    """
    scene = context.scene
    scene.render.fps = clip.fps
    scene.frame_start = clip.start_frame
    scene.frame_end = clip.end_frame

    if reset_pose:
        reset_armature_pose(armature_obj)

    action, slot = _ensure_action_and_slot(armature_obj, clip.name)
    _clear_slot_fcurves(action, slot)

    applied_bones: List[str] = []
    missing_bones: List[str] = []

    for bone_name, track in clip.tracks.items():
        pbone = armature_obj.pose.bones.get(bone_name)
        if pbone is None:
            missing_bones.append(bone_name)
            continue

        applied_bones.append(bone_name)

        for kf in track.keyframes:
            if kf.rot is not None:
                rx, ry, rz = (math.radians(a) for a in kf.rot)
                euler = Euler((rx, ry, rz), "XYZ")
                if pbone.rotation_mode == "QUATERNION":
                    pbone.rotation_quaternion = euler.to_quaternion()
                    pbone.keyframe_insert(data_path="rotation_quaternion", frame=kf.frame)
                elif pbone.rotation_mode == "AXIS_ANGLE":
                    quat = euler.to_quaternion()
                    axis, angle = quat.to_axis_angle()
                    pbone.rotation_axis_angle = (angle, axis.x, axis.y, axis.z)
                    pbone.keyframe_insert(data_path="rotation_axis_angle", frame=kf.frame)
                else:
                    pbone.rotation_euler = euler
                    pbone.keyframe_insert(data_path="rotation_euler", frame=kf.frame)

            if kf.loc is not None:
                pbone.location = kf.loc
                pbone.keyframe_insert(data_path="location", frame=kf.frame)

            if kf.scale is not None:
                pbone.scale = kf.scale
                pbone.keyframe_insert(data_path="scale", frame=kf.frame)

    _apply_interpolation(action, slot, clip)
    scene.frame_set(clip.start_frame)
    return applied_bones, missing_bones
