"""Blender 5.1+ Adapter for AnimForge.

This is the ONLY module that interacts with Blender's animation & armature APIs
(including Blender 5.0+ Slotted Actions). When Blender updates in the future,
API adjustments are isolated to this file.
"""

import importlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Vector

from .core import dsl as _core_dsl
from .core import ir as _core_ir
from .core import styles as _core_styles
from .core.dsl import Rig
from .core.ir import AnimClip


def reload_core_modules() -> None:
    """Hot-reload pure-Python core modules so new styles/primitives work without restarting Blender."""
    global Rig, AnimClip
    importlib.reload(_core_ir)
    importlib.reload(_core_styles)
    importlib.reload(_core_dsl)
    Rig = _core_dsl.Rig
    AnimClip = _core_ir.AnimClip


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
    """Export a compact JSON profile of the armature's bones (with local axes & length) for AI."""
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

        rot3 = rest_bone.matrix_local.to_3x3()
        ax_x = (rot3 @ Vector((1.0, 0.0, 0.0))).normalized()
        ax_y = (rot3 @ Vector((0.0, 1.0, 0.0))).normalized()
        ax_z = (rot3 @ Vector((0.0, 0.0, 1.0))).normalized()

        bones_data.append(
            {
                "name": pbone.name,
                "parent": pbone.parent.name if pbone.parent else None,
                "rot_mode": pbone.rotation_mode,
                "length": round(length, 4),
                "rest_dir": rest_dir,
                "axes": {
                    "x": [round(ax_x.x, 2), round(ax_x.y, 2), round(ax_x.z, 2)],
                    "y": [round(ax_y.x, 2), round(ax_y.y, 2), round(ax_y.z, 2)],
                    "z": [round(ax_z.x, 2), round(ax_z.y, 2), round(ax_z.z, 2)],
                },
            }
        )

    profile = {
        "armature": armature_obj.name,
        "armature_scale": [round(s, 3) for s in armature_obj.scale],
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

    # Ensure newly added styles/DSL helpers are picked up without restarting Blender
    reload_core_modules()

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


def list_armature_actions(armature_obj: bpy.types.Object) -> List[str]:
    """Return sorted action names available on the armature's NLA tracks or Blender data."""
    names: List[str] = []
    seen = set()
    ad = armature_obj.animation_data
    if ad is not None:
        for track in ad.nla_tracks:
            for strip in track.strips:
                if strip.action and strip.action.name not in seen:
                    seen.add(strip.action.name)
                    names.append(strip.action.name)
        if ad.action and ad.action.name not in seen:
            seen.add(ad.action.name)
            names.append(ad.action.name)
    for act in bpy.data.actions:
        if act.name not in seen:
            seen.add(act.name)
            names.append(act.name)
    return names


def switch_active_action(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    action_name: str,
) -> Tuple[int, int]:
    """Switch the active Slotted Action on `armature_obj` and sync scene frame range."""
    action = bpy.data.actions.get(action_name)
    if action is None:
        raise ValueError(f"Action '{action_name}' not found")

    if armature_obj.animation_data is None:
        armature_obj.animation_data_create()

    reset_armature_pose(armature_obj)
    armature_obj.animation_data.action = action

    slot = None
    for existing in action.slots:
        if existing.target_id_type == "OBJECT":
            slot = existing
            break
    if slot is None:
        slot = action.slots.new(id_type="OBJECT", name=armature_obj.name)
    armature_obj.animation_data.action_slot = slot

    # Prefer NLA strip bounds if present (preserves exact loop end_frame without closing key)
    start_f, end_f = 1, 24
    found_nla = False
    for track in armature_obj.animation_data.nla_tracks:
        for strip in track.strips:
            if strip.action == action:
                start_f = int(round(strip.action_frame_start))
                end_f = int(round(strip.action_frame_end))
                found_nla = True
                break
        if found_nla:
            break

    if not found_nla:
        f_start, f_end = action.frame_range
        start_f = int(round(f_start))
        end_f = max(start_f, int(round(f_end)))

    context.scene.frame_start = start_f
    context.scene.frame_end = end_f
    context.scene.frame_set(start_f)
    return start_f, end_f


def batch_apply_folder_to_nla(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    folder_path: Path,
    reset_pose: bool = True,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Apply all `*.py` clip scripts in `folder_path` and push each onto a clean NLA track.

    Returns (applied_clip_names, missing_bones_by_clip).
    """
    if not folder_path.exists() or not folder_path.is_dir():
        raise FileNotFoundError(f"Clips folder not found: {folder_path}")

    scripts = sorted(p for p in folder_path.glob("*.py") if not p.name.startswith("_"))
    if not scripts:
        raise FileNotFoundError(f"No .py clip scripts found in: {folder_path}")

    if armature_obj.animation_data is None:
        armature_obj.animation_data_create()

    # Replace existing NLA tracks cleanly
    while len(armature_obj.animation_data.nla_tracks) > 0:
        armature_obj.animation_data.nla_tracks.remove(armature_obj.animation_data.nla_tracks[0])

    applied_names: List[str] = []
    missing_map: Dict[str, List[str]] = {}

    for script in scripts:
        clip = load_clip_from_file(script)
        _, missing = apply_clip_to_armature(context, armature_obj, clip, reset_pose=reset_pose)
        if missing:
            missing_map[clip.name] = missing

        act = armature_obj.animation_data.action
        act.use_fake_user = True

        track = armature_obj.animation_data.nla_tracks.new()
        track.name = clip.name
        strip = track.strips.new(clip.name, clip.start_frame, act)
        strip.action_frame_start = clip.start_frame
        strip.action_frame_end = clip.end_frame
        strip.frame_end = clip.end_frame
        track.mute = True  # Muted for clean single-action preview; unmuted automatically on GLB export
        applied_names.append(clip.name)

    if applied_names:
        first_preview = "idle_shamble" if "idle_shamble" in applied_names else applied_names[0]
        switch_active_action(context, armature_obj, first_preview)

    return applied_names, missing_map


def export_game_glb(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    out_path: Path,
) -> Path:
    """Export scene/armature to `.glb` with ALL NLA Tracks cleanly unmuted for Godot/Unity."""
    ad = armature_obj.animation_data
    if ad is None or len(ad.nla_tracks) == 0:
        raise RuntimeError("No NLA tracks found on Armature. Run 'Batch Apply -> NLA' first.")

    prev_action = ad.action
    prev_slot = getattr(ad, "action_slot", None)
    prev_mutes = [t.mute for t in ad.nla_tracks]

    try:
        for t in ad.nla_tracks:
            t.mute = False
        ad.action = None

        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(out_path),
            export_format="GLB",
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_nla_strips=True,
            export_nla_strips_merged_animation_name="Animation",
            export_bake_animation=False,
        )
    finally:
        for t, was_muted in zip(ad.nla_tracks, prev_mutes):
            t.mute = was_muted
        ad.action = prev_action
        if prev_action is not None and prev_slot is not None:
            ad.action_slot = prev_slot

    return out_path
