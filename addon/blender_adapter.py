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
from .core import rig_space as _core_rig_space
from .core import styles as _core_styles
from .core.dsl import Rig
from .core.ir import AnimClip
from .core.rig_space import RigSpace, calibrate_rig_space


def reload_core_modules() -> None:
    """Hot-reload pure-Python core modules so new styles/primitives work without restarting Blender."""
    global Rig, AnimClip, RigSpace, calibrate_rig_space
    importlib.reload(_core_ir)
    importlib.reload(_core_rig_space)
    importlib.reload(_core_styles)
    importlib.reload(_core_dsl)
    Rig = _core_dsl.Rig
    AnimClip = _core_ir.AnimClip
    RigSpace = _core_rig_space.RigSpace
    calibrate_rig_space = _core_rig_space.calibrate_rig_space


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


def build_rig_profile_dict(
    armature_obj: bpy.types.Object,
    forward_override: Optional[str] = None,
) -> Dict[str, object]:
    """Build an in-memory v0.5 rig profile with CharacterFrame, RestPose, and JointAxes."""
    bones_data: List[Dict[str, object]] = []
    for pbone in armature_obj.pose.bones:
        rest_bone = pbone.bone
        head = rest_bone.head_local
        tail = rest_bone.tail_local
        vec = tail - head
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
                "head": [round(head.x, 4), round(head.y, 4), round(head.z, 4)],
                "tail": [round(tail.x, 4), round(tail.y, 4), round(tail.z, 4)],
                "rest_dir": rest_dir,
                "axes": {
                    "x": [round(ax_x.x, 2), round(ax_x.y, 2), round(ax_x.z, 2)],
                    "y": [round(ax_y.x, 2), round(ax_y.y, 2), round(ax_y.z, 2)],
                    "z": [round(ax_z.x, 2), round(ax_z.y, 2), round(ax_z.z, 2)],
                },
            }
        )

    profile: Dict[str, object] = {
        "schema_version": "0.5",
        "armature": armature_obj.name,
        "armature_scale": [round(s, 3) for s in armature_obj.scale],
        "bone_count": len(bones_data),
        "bones": bones_data,
    }

    space = calibrate_rig_space(profile, forward_override=forward_override)
    profile.update(space.to_dict())
    return profile


def calibrate_armature_space(
    armature_obj: bpy.types.Object,
    forward_override: Optional[str] = None,
) -> RigSpace:
    """Compute a live `RigSpace` directly from a Blender Armature."""
    profile = build_rig_profile_dict(armature_obj, forward_override=forward_override)
    return calibrate_rig_space(profile, forward_override=forward_override)


def export_rig_profile(
    armature_obj: bpy.types.Object,
    out_path: Path,
    forward_override: Optional[str] = None,
) -> Path:
    """Export a calibrated JSON profile (v0.5) of the armature's bones & CharacterFrame for AI."""
    profile = build_rig_profile_dict(armature_obj, forward_override=forward_override)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return out_path


def load_clip_from_file(
    script_path: Path,
    rig_space: Optional[RigSpace] = None,
) -> AnimClip:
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

    rig = Rig(space=rig_space)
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
    _apply_ground_contact_locks(armature_obj, clip)
    scene.frame_set(clip.start_frame)
    return applied_bones, missing_bones


def _keyframe_constraint_curve(
    con: bpy.types.Constraint,
    values_by_frame: List[Tuple[int, float]],
) -> None:
    """Keyframe `con.influence` only at transition points (clean, zero clutter)."""
    prev_val: Optional[float] = None
    prev_f: Optional[int] = None
    for idx, (f, val) in enumerate(values_by_frame):
        is_last = idx == len(values_by_frame) - 1
        if prev_val is None or val != prev_val or is_last:
            if prev_val is not None and val != prev_val and prev_f is not None and f - 1 > prev_f:
                con.influence = prev_val
                con.keyframe_insert(data_path="influence", frame=f - 1)
            con.influence = val
            con.keyframe_insert(data_path="influence", frame=f)
            prev_val = val
            prev_f = f


def _apply_ground_contact_locks(
    armature_obj: bpy.types.Object,
    clip: AnimClip,
) -> None:
    """Auto FK/IK Switching driven by `clip.contacts` and IK track presence.

    - Hands (`forearm.L/R` `AF_IK`): automatically switched to pure FK (`0.0`) when
      no `IK_Hand.L/R` keyframes exist (scale/proportion-invariant rotation + joint limits),
      and kept at `1.0` when `IK_Hand.L/R` is explicitly driven.
    - Feet (`shin.L/R` `AF_IK` + `foot.L/R` `AF_GROUND_ROT`): when `clip.contacts` is used,
      automatically pinned in IK (`1.0`) during `rig.ground()` spans and released to pure FK
      (`0.0`) when lifted (kicks, ballet, jumps) so limbs use natural rotation & never pole-flip.
    """
    space = calibrate_armature_space(armature_obj)
    f_start, f_end = int(clip.start_frame), int(clip.end_frame)

    # 1. Auto FK/IK for Arms: pure FK whenever IK_Hand.<side> is unused in this clip
    for side in ("L", "R"):
        forearm_name = space.bone_for(f"forearm.{side}")
        pbone = armature_obj.pose.bones.get(forearm_name)
        if pbone is None:
            continue
        ik_con = pbone.constraints.get("AF_IK")
        if ik_con is None:
            continue
        ik_hand_track = clip.tracks.get(f"IK_Hand.{side}")
        use_arm_ik = bool(ik_hand_track and ik_hand_track.keyframes)
        val = 1.0 if use_arm_ik else 0.0
        ik_con.influence = val
        ik_con.keyframe_insert(data_path="influence", frame=f_start)
        if f_end > f_start:
            ik_con.keyframe_insert(data_path="influence", frame=f_end)

    # 2. Auto FK/IK + Flat-Foot Lock for Legs when ContactSpans are declared
    if not clip.contacts:
        return

    for side in ("L", "R"):
        shin_name = space.bone_for(f"shin.{side}")
        foot_name = space.bone_for(f"foot.{side}")
        pb_shin = armature_obj.pose.bones.get(shin_name)
        pb_foot = armature_obj.pose.bones.get(foot_name)

        grounded_curve = [
            (f, 1.0 if clip.is_foot_grounded(side, f) else 0.0)
            for f in range(f_start, f_end + 1)
        ]

        if pb_shin is not None:
            ik_con = pb_shin.constraints.get("AF_IK")
            if ik_con is not None:
                # Blend IK smoothly over 3 frames around lift/land transitions
                _keyframe_constraint_curve(ik_con, grounded_curve)

        if pb_foot is not None:
            rot_con = pb_foot.constraints.get("AF_GROUND_ROT")
            if rot_con is not None:
                _keyframe_constraint_curve(rot_con, grounded_curve)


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

    rig_space = calibrate_armature_space(armature_obj)
    for script in scripts:
        clip = load_clip_from_file(script, rig_space=rig_space)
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
    debug_col = bpy.data.collections.get("AnimForge_Debug")
    prev_debug_hide = debug_col.hide_viewport if debug_col is not None else None

    try:
        if debug_col is not None:
            debug_col.hide_viewport = True
        for t in ad.nla_tracks:
            t.mute = False
        ad.action = None

        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(out_path),
            export_format="GLB",
            use_visible=True,
            export_animations=True,
            export_animation_mode="ACTIONS",
            export_bake_animation=True,
            export_force_sampling=True,
        )
    finally:
        if debug_col is not None and prev_debug_hide is not None:
            debug_col.hide_viewport = prev_debug_hide
        for t, was_muted in zip(ad.nla_tracks, prev_mutes):
            t.mute = was_muted
        ad.action = prev_action
        if prev_action is not None and prev_slot is not None:
            ad.action_slot = prev_slot

    return out_path


def clear_character_frame_gizmo(context: bpy.types.Context) -> None:
    """Remove all debug Character Frame gizmo objects (`AnimForge_Debug` collection)."""
    col = bpy.data.collections.get("AnimForge_Debug")
    if col is None:
        return
    for obj in list(col.objects):
        mesh_data = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh_data is not None and mesh_data.users == 0:
            bpy.data.meshes.remove(mesh_data)
    if col.name in context.scene.collection.children:
        context.scene.collection.children.unlink(col)
    bpy.data.collections.remove(col)


def toggle_character_frame_gizmo(
    context: bpy.types.Context,
    armature_obj: bpy.types.Object,
    forward_override: Optional[str] = None,
) -> bool:
    """Toggle a lightweight wireframe Character Frame + anchor gizmo in `AnimForge_Debug`.

    Returns True if the gizmo is now visible, False if it was cleared.
    """
    existing = bpy.data.collections.get("AnimForge_Debug")
    if existing is not None and len(existing.objects) > 0:
        clear_character_frame_gizmo(context)
        return False

    space = calibrate_armature_space(armature_obj, forward_override=forward_override)
    frame = space.frame

    col = bpy.data.collections.new("AnimForge_Debug")
    context.scene.collection.children.link(col)

    # Single wireframe mesh containing bounding box + forward/up/left axis rays
    hw = max(0.2, frame.shoulder_width * 1.1)
    hd = max(0.2, frame.arm_length * 0.65)
    o = Vector(frame.origin)
    fwd = Vector(frame.forward)
    up = Vector(frame.up)
    right = Vector(frame.right)

    def _pt(f_val: float, r_val: float, u_val: float) -> Tuple[float, float, float]:
        p = o + fwd * f_val + right * r_val + up * u_val
        return (p.x, p.y, p.z)

    verts = [
        _pt(-hd, -hw, 0.0),           # 0
        _pt(hd, -hw, 0.0),            # 1
        _pt(hd, hw, 0.0),             # 2
        _pt(-hd, hw, 0.0),            # 3
        _pt(-hd, -hw, frame.height),  # 4
        _pt(hd, -hw, frame.height),   # 5
        _pt(hd, hw, frame.height),    # 6
        _pt(-hd, hw, frame.height),   # 7
        # Forward arrow from chest height
        _pt(0.0, 0.0, frame.shoulder_height * 0.9),                   # 8
        _pt(frame.arm_length * 1.1, 0.0, frame.shoulder_height * 0.9),  # 9
        _pt(frame.arm_length * 0.9, -hw * 0.35, frame.shoulder_height * 0.9),  # 10
        _pt(frame.arm_length * 0.9, hw * 0.35, frame.shoulder_height * 0.9),   # 11
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
        (8, 9), (9, 10), (9, 11),
    ]

    mesh = bpy.data.meshes.new("AF_CharacterFrame_Mesh")
    mesh.from_pydata(verts, edges, [])
    mesh.update()

    cage_obj = bpy.data.objects.new(f"AF_Frame_{armature_obj.name}", mesh)
    cage_obj.parent = armature_obj
    cage_obj.display_type = "WIRE"
    cage_obj.hide_render = True
    cage_obj.show_name = True
    col.objects.link(cage_obj)

    # Lightweight Empty markers for key spatial anchors
    for anchor_name in ("STRIKE_FWD", "GUARD_FACE_L", "GUARD_FACE_R", "CHEST_FRONT", "FLOOR_L", "FLOOR_R"):
        pos = frame.anchor_local(anchor_name)
        emp = bpy.data.objects.new(f"AF_{anchor_name}", None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = max(0.04, frame.height * 0.04)
        emp.location = Vector(pos)
        emp.parent = armature_obj
        emp.hide_render = True
        emp.show_name = True
        col.objects.link(emp)

    return True
