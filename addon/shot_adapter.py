"""Blender 5.1+ Shot / Director Adapter for AnimForge Film Mode.

Handles:
- Exporting `scene_profile.json` (all armatures + props with world coordinates & bounding boxes)
- Applying unified Shot scripts (`def build_shot(shot):`):
  - Layer 1: Repeating base cycles on `AF_Base` NLA track
  - Layer 2: Continuous hero acting on `AF_Acting` NLA track (overrides base bones)
  - Layer 3: World-space object locomotion (`AF_Move` NLA track)
  - Prop attach/detach (`CHILD_OF` constraints) + prop locomotion
  - Delegated dynamic Stage (cameras/lighting) & FX
"""

import importlib.util
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
from mathutils import Vector

from . import blender_adapter as anim_adapter
from . import fx_adapter
from . import stage_adapter
from .core.shot_dsl import Shot
from .core.shot_ir import ActorTrackSpec, ObjectMoveSpec, PropTrackSpec, ShotSpec

AF_NLA_PREFIX = "AF_"
AF_PROP_CONSTRAINT_PREFIX = "AF_Attach_"
IGNORED_COLLECTIONS = {"AnimForge_Stage", "AnimForge_FX"}


def _in_ignored_collection(obj: bpy.types.Object) -> bool:
    for col in obj.users_collection:
        if col.name in IGNORED_COLLECTIONS:
            return True
    return False


def _world_bbox(obj: bpy.types.Object) -> Tuple[List[float], List[float]]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return (
        [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
    )


def export_scene_profile(context: bpy.types.Context, out_path: Path) -> Tuple[Path, int, int]:
    """Export all scene Armatures and main Props/Meshes to `scene_profile.json`."""
    scene = context.scene
    armatures_data: List[Dict[str, object]] = []
    objects_data: List[Dict[str, object]] = []

    for obj in scene.objects:
        if _in_ignored_collection(obj):
            continue

        loc = obj.matrix_world.translation
        rot_deg = [round(math.degrees(a), 1) for a in obj.matrix_world.to_euler("XYZ")]

        if obj.type == "ARMATURE":
            bones_data: List[Dict[str, object]] = []
            for pbone in obj.pose.bones:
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

            armatures_data.append(
                {
                    "name": obj.name,
                    "loc": [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
                    "rot_deg": rot_deg,
                    "bone_count": len(bones_data),
                    "bones": bones_data,
                }
            )
        elif obj.type in {"MESH", "EMPTY"}:
            # Skip child meshes parented directly to an Armature (they move with the rig)
            if obj.parent is not None and obj.parent.type == "ARMATURE":
                continue
            entry: Dict[str, object] = {
                "name": obj.name,
                "type": obj.type,
                "loc": [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
                "rot_deg": rot_deg,
                "dimensions": [
                    round(obj.dimensions.x, 3),
                    round(obj.dimensions.y, 3),
                    round(obj.dimensions.z, 3),
                ],
            }
            if obj.type == "MESH":
                bmin, bmax = _world_bbox(obj)
                entry["bbox_min"] = bmin
                entry["bbox_max"] = bmax
            objects_data.append(entry)

    profile = {
        "scene": scene.name,
        "fps": scene.render.fps,
        "armatures": armatures_data,
        "objects": objects_data,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return out_path, len(armatures_data), len(objects_data)


def load_shot_from_file(script_path: Path) -> ShotSpec:
    """Load and execute a Shot script defining `def build_shot(shot):`."""
    if not script_path.exists():
        raise FileNotFoundError(f"Shot script not found: {script_path}")

    spec = importlib.util.spec_from_file_location("animforge_user_shot", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load shot script: {script_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    build_fn = getattr(module, "build_shot", None)
    if not callable(build_fn):
        raise AttributeError(
            f"Shot script '{script_path.name}' must define `def build_shot(shot):`"
        )

    shot = Shot()
    build_fn(shot)
    return shot.spec


def _clear_af_nla_tracks(obj: bpy.types.Object) -> int:
    """Remove all AnimForge (`AF_*`) NLA tracks from `obj`."""
    anim_data = obj.animation_data
    if anim_data is None:
        return 0
    removed = 0
    for track in list(anim_data.nla_tracks):
        if track.name.startswith(AF_NLA_PREFIX):
            anim_data.nla_tracks.remove(track)
            removed += 1
    return removed


def _clear_af_constraints(obj: bpy.types.Object) -> int:
    removed = 0
    for con in list(obj.constraints):
        if con.name.startswith(AF_PROP_CONSTRAINT_PREFIX):
            obj.constraints.remove(con)
            removed += 1
    return removed


def _resolve_clip_path(workspace_dir: Optional[Path], clip_name: str) -> Path:
    candidate = Path(clip_name)
    if candidate.is_file():
        return candidate
    if workspace_dir is not None:
        stem = clip_name[:-3] if clip_name.endswith(".py") else clip_name
        p = workspace_dir / "clips" / f"{stem}.py"
        if p.exists():
            return p
    raise FileNotFoundError(f"Could not find clip '{clip_name}' in workspace/clips/")


def _push_action_to_nla(
    obj: bpy.types.Object,
    track_name: str,
    strip_name: str,
    action: bpy.types.Action,
    slot: object,
    start: int,
    action_start: float,
    action_end: float,
    repeat: float = 1.0,
    scale: float = 1.0,
    blend_in: float = 0.0,
    blend_out: float = 0.0,
    blend_type: str = "REPLACE",
    extrapolation: str = "NOTHING",
) -> bpy.types.NlaStrip:
    anim_data = obj.animation_data
    if anim_data is None:
        anim_data = obj.animation_data_create()

    track = anim_data.nla_tracks.get(track_name)
    if track is None:
        track = anim_data.nla_tracks.new()
        track.name = track_name

    strip = track.strips.new(name=strip_name, start=int(start), action=action)
    if hasattr(strip, "action_slot"):
        strip.action_slot = slot
    strip.action_frame_start = float(action_start)
    strip.action_frame_end = float(action_end)
    strip.scale = float(scale)
    strip.repeat = max(1.0, float(repeat))
    strip.blend_in = float(blend_in)
    strip.blend_out = float(blend_out)
    strip.blend_type = blend_type
    strip.extrapolation = extrapolation
    return strip


def _apply_object_moves(
    obj: bpy.types.Object,
    action_name: str,
    start_frame: int,
    end_frame: int,
    start_loc: Optional[Tuple[float, float, float]],
    start_rot_z: Optional[float],
    moves: List[ObjectMoveSpec],
) -> None:
    """Write world-space location & Z-rotation keyframes to a Slotted Action and push to `AF_Move`."""
    if start_loc is None and start_rot_z is None and not moves:
        return

    action, slot = anim_adapter._ensure_action_and_slot(obj, action_name)
    anim_adapter._clear_slot_fcurves(action, slot)

    cur_loc = Vector(start_loc) if start_loc is not None else obj.location.copy()
    cur_rot = obj.rotation_euler.copy()
    if start_rot_z is not None:
        cur_rot.z = math.radians(start_rot_z)

    obj.location = cur_loc
    obj.rotation_euler = cur_rot
    obj.keyframe_insert(data_path="location", frame=start_frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=start_frame)

    for mv in sorted(moves, key=lambda m: m.start):
        if mv.from_loc is not None:
            cur_loc = Vector(mv.from_loc)
        obj.location = cur_loc
        obj.rotation_euler = cur_rot
        obj.keyframe_insert(data_path="location", frame=mv.start)
        obj.keyframe_insert(data_path="rotation_euler", frame=mv.start)

        next_loc = Vector(mv.to_loc) if mv.to_loc is not None else cur_loc.copy()
        next_rot = cur_rot.copy()

        if mv.face_motion and mv.to_loc is not None:
            dx = next_loc.x - cur_loc.x
            dy = next_loc.y - cur_loc.y
            if math.hypot(dx, dy) > 1e-4:
                # Blender default character forward is -Y
                yaw = math.atan2(dx, -dy)
                cur_rot.z = yaw
                next_rot.z = yaw
                obj.rotation_euler = cur_rot
                obj.keyframe_insert(data_path="rotation_euler", frame=mv.start)
        elif mv.to_rot_z is not None:
            next_rot.z = math.radians(mv.to_rot_z)

        obj.location = next_loc
        obj.rotation_euler = next_rot
        obj.keyframe_insert(data_path="location", frame=mv.end)
        obj.keyframe_insert(data_path="rotation_euler", frame=mv.end)

        cur_loc = next_loc
        cur_rot = next_rot

    _push_action_to_nla(
        obj,
        track_name="AF_Move",
        strip_name=action_name,
        action=action,
        slot=slot,
        start=start_frame,
        action_start=float(start_frame),
        action_end=float(end_frame),
        blend_type="REPLACE",
        extrapolation="HOLD",
    )
    obj.animation_data.action = None


def _apply_actor_track(
    context: bpy.types.Context,
    shot_spec: ShotSpec,
    actor_spec: ActorTrackSpec,
    workspace_dir: Optional[Path],
) -> bool:
    armature = bpy.data.objects.get(actor_spec.name)
    if armature is None or armature.type != "ARMATURE":
        return False

    anim_adapter.reset_armature_pose(armature)
    _clear_af_nla_tracks(armature)

    # Layer 1: Base Cycles (`AF_Base`)
    for idx, loop in enumerate(sorted(actor_spec.loops, key=lambda l: l.start)):
        clip_path = _resolve_clip_path(workspace_dir, loop.clip_name)
        clip = anim_adapter.load_clip_from_file(clip_path)
        clip.name = f"AF_Loop_{shot_spec.name}_{actor_spec.name}_{loop.clip_name}_{idx}"

        anim_adapter.apply_clip_to_armature(context, armature, clip, reset_pose=True)
        action = armature.animation_data.action
        slot = armature.animation_data.action_slot

        # Detect loop-closing keyframe at end_frame + 1 for seamless cycle duration
        max_kf = max(
            (kf.frame for t in clip.tracks.values() for kf in t.keyframes),
            default=clip.end_frame,
        )
        act_start = float(clip.start_frame)
        act_end = float(clip.end_frame + 1) if max_kf >= clip.end_frame + 1 else float(clip.end_frame)
        cycle_len = max(1.0, act_end - act_start)
        strip_scale = 1.0 / loop.speed
        desired_len = max(1.0, float(loop.end - loop.start + 1))
        repeat_cnt = max(1.0, desired_len / (cycle_len * strip_scale))

        _push_action_to_nla(
            armature,
            track_name="AF_Base",
            strip_name=f"{loop.clip_name}_{idx}",
            action=action,
            slot=slot,
            start=loop.start,
            action_start=act_start,
            action_end=act_end,
            repeat=repeat_cnt,
            scale=strip_scale,
            blend_in=float(loop.blend_in),
            blend_out=float(loop.blend_out),
            blend_type="REPLACE",
            extrapolation="NOTHING",
        )
        armature.animation_data.action = None

    # Layer 2: Continuous Hero Acting (`AF_Acting` — placed above AF_Base)
    if actor_spec.acting_clip is not None and actor_spec.acting_clip.tracks:
        anim_adapter.apply_clip_to_armature(
            context, armature, actor_spec.acting_clip, reset_pose=True
        )
        action = armature.animation_data.action
        slot = armature.animation_data.action_slot
        _push_action_to_nla(
            armature,
            track_name="AF_Acting",
            strip_name=actor_spec.acting_clip.name,
            action=action,
            slot=slot,
            start=shot_spec.start_frame,
            action_start=float(shot_spec.start_frame),
            action_end=float(shot_spec.end_frame),
            blend_type="REPLACE",
            extrapolation="NOTHING",
        )
        armature.animation_data.action = None

    # Layer 3: World-Space Object Locomotion (`AF_Move`)
    _apply_object_moves(
        armature,
        action_name=f"AF_Move_{shot_spec.name}_{actor_spec.name}",
        start_frame=shot_spec.start_frame,
        end_frame=shot_spec.end_frame,
        start_loc=actor_spec.start_loc,
        start_rot_z=actor_spec.start_rot_z,
        moves=actor_spec.moves,
    )

    if armature.animation_data is not None:
        armature.animation_data.action = None
    return True


def _apply_prop_track(shot_spec: ShotSpec, prop_spec: PropTrackSpec) -> bool:
    prop_obj = bpy.data.objects.get(prop_spec.name)
    if prop_obj is None:
        return False

    _clear_af_nla_tracks(prop_obj)
    _clear_af_constraints(prop_obj)

    for idx, att in enumerate(prop_spec.attaches):
        target_obj = bpy.data.objects.get(att.target_actor)
        if target_obj is None:
            continue
        con = prop_obj.constraints.new(type="CHILD_OF")
        con.name = f"{AF_PROP_CONSTRAINT_PREFIX}{idx}"
        con.target = target_obj
        if att.bone and target_obj.type == "ARMATURE" and att.bone in target_obj.pose.bones:
            con.subtarget = att.bone

        # Keyframe influence 0 -> 1 at attach frame
        con.influence = 0.0
        con.keyframe_insert(data_path="influence", frame=max(shot_spec.start_frame, att.frame - 1))
        con.influence = 1.0
        con.keyframe_insert(data_path="influence", frame=att.frame)

        # Match any subsequent detach frame
        for det in sorted(prop_spec.detaches, key=lambda d: d.frame):
            if det.frame > att.frame:
                con.influence = 1.0
                con.keyframe_insert(data_path="influence", frame=det.frame - 1)
                con.influence = 0.0
                con.keyframe_insert(data_path="influence", frame=det.frame)
                break

    _apply_object_moves(
        prop_obj,
        action_name=f"AF_Move_{shot_spec.name}_{prop_spec.name}",
        start_frame=shot_spec.start_frame,
        end_frame=shot_spec.end_frame,
        start_loc=prop_spec.start_loc,
        start_rot_z=None,
        moves=prop_spec.moves,
    )
    return True


def clear_shot(context: bpy.types.Context) -> Tuple[int, int, int]:
    """Clear all AnimForge NLA tracks, prop attach constraints, Stage, and FX."""
    nla_removed = 0
    for obj in context.scene.objects:
        nla_removed += _clear_af_nla_tracks(obj)
        _clear_af_constraints(obj)
        if obj.type == "ARMATURE":
            anim_adapter.reset_armature_pose(obj)

    stage_removed = stage_adapter.clear_stage(context)
    fx_removed = fx_adapter.clear_fx(context)
    return nla_removed, stage_removed, fx_removed


def apply_shot_to_scene(
    context: bpy.types.Context,
    shot_spec: ShotSpec,
    workspace_dir: Optional[Path] = None,
) -> Dict[str, object]:
    """Apply a complete unified ShotSpec (Actors + Props + Stage + FX) to the scene."""
    scene = context.scene
    scene.render.fps = shot_spec.fps
    scene.frame_start = shot_spec.start_frame
    scene.frame_end = shot_spec.end_frame

    applied_actors: List[str] = []
    missing_actors: List[str] = []
    first_actor_obj: Optional[bpy.types.Object] = None

    for name, actor_spec in shot_spec.actors.items():
        if _apply_actor_track(context, shot_spec, actor_spec, workspace_dir):
            applied_actors.append(name)
            if first_actor_obj is None:
                first_actor_obj = bpy.data.objects.get(name)
        else:
            missing_actors.append(name)

    applied_props: List[str] = []
    for name, prop_spec in shot_spec.props.items():
        if _apply_prop_track(shot_spec, prop_spec):
            applied_props.append(name)

    # Restore scene frame range (in case sub-clip apply altered frame_end)
    scene.render.fps = shot_spec.fps
    scene.frame_start = shot_spec.start_frame
    scene.frame_end = shot_spec.end_frame

    cams, lights = 0, 0
    if shot_spec.stage.cameras or shot_spec.stage.lighting is not None:
        cams, lights = stage_adapter.apply_stage_to_scene(
            context,
            shot_spec.stage,
            target_obj=first_actor_obj,
        )

    fx_count = 0
    if shot_spec.fx.events:
        fx_count = fx_adapter.apply_fx_to_scene(
            context,
            shot_spec.fx,
            target_obj=first_actor_obj,
            workspace_dir=workspace_dir,
        )

    scene.frame_set(shot_spec.start_frame)
    return {
        "actors": applied_actors,
        "missing_actors": missing_actors,
        "props": applied_props,
        "cameras": cams,
        "lights": lights,
        "fx": fx_count,
    }
