"""Blender 5.1+ Stage Adapter for AnimForge (Cameras, Multi-cam Cuts & Lighting).

Isolated from `blender_adapter.py` so Stage remains 100% optional.
All generated objects live inside the `AnimForge_Stage` collection so re-applying
or clearing never touches user meshes, armatures, or custom lights.
"""

import importlib.util
import math
import random
from pathlib import Path
from typing import Optional, Tuple

import bpy
from mathutils import Vector

from .core.stage_dsl import Stage
from .core.stage_ir import CameraShot, LightRigSpec, StageSpec

STAGE_COLLECTION_NAME = "AnimForge_Stage"
MARKER_PREFIX = "AF_Cam_"


def load_stage_from_file(script_path: Path) -> StageSpec:
    """Load and execute a stage Python script defining `build_stage(stage)`."""
    if not script_path.exists():
        raise FileNotFoundError(f"Stage script not found: {script_path}")

    spec = importlib.util.spec_from_file_location("animforge_user_stage", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load stage script: {script_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    build_fn = getattr(module, "build_stage", None)
    if not callable(build_fn):
        raise AttributeError(
            f"Stage script '{script_path.name}' must define `def build_stage(stage):`"
        )

    stage = Stage()
    build_fn(stage)
    return stage.spec


def _get_or_create_stage_collection(scene: bpy.types.Scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(STAGE_COLLECTION_NAME)
    if col is None:
        col = bpy.data.collections.new(STAGE_COLLECTION_NAME)
        scene.collection.children.link(col)
    elif col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def clear_stage(context: bpy.types.Context) -> int:
    """Remove all objects created in the `AnimForge_Stage` collection and AF markers."""
    scene = context.scene
    removed = 0

    col = bpy.data.collections.get(STAGE_COLLECTION_NAME)
    if col is not None:
        for obj in list(col.objects):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
            removed += 1

    for marker in list(scene.timeline_markers):
        if marker.name.startswith(MARKER_PREFIX):
            scene.timeline_markers.remove(marker)

    return removed


def _aim_object_at(obj: bpy.types.Object, target_pos: Vector) -> None:
    """Orient a Light or Camera directly toward `target_pos`."""
    direction = target_pos - obj.location
    if direction.length > 1e-6:
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_area_light(
    col: bpy.types.Collection,
    name: str,
    location: Vector,
    aim_at: Vector,
    energy: float,
    color: Tuple[float, float, float],
    size: float = 2.0,
) -> bpy.types.Object:
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.color = color
    light_data.size = size

    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    col.objects.link(light_obj)
    light_obj.location = location
    _aim_object_at(light_obj, aim_at)
    return light_obj


def _apply_world_mood(
    scene: bpy.types.Scene,
    color: Tuple[float, float, float, float],
    strength: float,
) -> None:
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("AnimForge_World")
        scene.world = world

    world.use_nodes = True
    nt = world.node_tree
    if nt is None:
        return

    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs[0].default_value = color
        bg.inputs[1].default_value = strength


def _build_lighting(
    scene: bpy.types.Scene,
    col: bpy.types.Collection,
    spec: LightRigSpec,
    origin: Vector,
) -> int:
    aim = origin + Vector((0.0, 0.0, 1.1))

    if spec.preset == "gibbson_rim":
        world_str = 0.12 if spec.world_strength is None else spec.world_strength
        key_e = 220.0 if spec.key_energy is None else spec.key_energy
        _apply_world_mood(scene, (0.03, 0.04, 0.07, 1.0), world_str)

        _create_area_light(
            col,
            "AF_Light_Key",
            origin + Vector((2.6, -2.8, 2.8)),
            aim,
            energy=key_e,
            color=(1.0, 0.94, 0.86),
            size=1.8,
        )
        _create_area_light(
            col,
            "AF_Light_Fill",
            origin + Vector((-3.0, -2.0, 1.5)),
            aim,
            energy=45.0,
            color=(0.55, 0.7, 1.0),
            size=3.0,
        )
        _create_area_light(
            col,
            "AF_Light_Rim",
            origin + Vector((-1.4, 2.8, 2.4)),
            aim,
            energy=650.0,
            color=spec.rim_color,
            size=1.4,
        )
        return 3

    # Default: "kotte_clean"
    world_str = 0.75 if spec.world_strength is None else spec.world_strength
    key_e = 360.0 if spec.key_energy is None else spec.key_energy
    _apply_world_mood(scene, (0.78, 0.83, 0.9, 1.0), world_str)

    _create_area_light(
        col,
        "AF_Light_Key",
        origin + Vector((2.8, -3.2, 3.2)),
        aim,
        energy=key_e,
        color=(1.0, 0.98, 0.94),
        size=2.5,
    )
    _create_area_light(
        col,
        "AF_Light_Fill",
        origin + Vector((-3.2, -2.4, 2.0)),
        aim,
        energy=150.0,
        color=(0.9, 0.95, 1.0),
        size=3.5,
    )
    _create_area_light(
        col,
        "AF_Light_Rim",
        origin + Vector((0.0, 3.0, 2.8)),
        aim,
        energy=180.0,
        color=(1.0, 1.0, 1.0),
        size=2.2,
    )
    return 3


def _build_camera(
    scene: bpy.types.Scene,
    col: bpy.types.Collection,
    shot: CameraShot,
    origin: Vector,
    default_target: Optional[bpy.types.Object] = None,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name=f"AF_{shot.name}")
    cam_data.lens = shot.lens

    cam_obj = bpy.data.objects.new(name=f"AF_{shot.name}", object_data=cam_data)
    col.objects.link(cam_obj)

    # Resolve per-camera target: supports a single object name OR a multi-actor list
    # (creating a live midpoint Empty that automatically frames all listed actors!)
    cam_target = default_target
    if isinstance(shot.target, list) and shot.target:
        objs = [bpy.data.objects.get(n) for n in shot.target]
        objs = [o for o in objs if o is not None]
        if len(objs) == 1:
            cam_target = objs[0]
        elif len(objs) >= 2:
            mid = bpy.data.objects.new(name=f"AF_Mid_{shot.name}", object_data=None)
            mid.empty_display_size = 0.25
            mid.empty_display_type = "SPHERE"
            col.objects.link(mid)
            for idx, target_o in enumerate(objs):
                con = mid.constraints.new(type="COPY_LOCATION")
                con.target = target_o
                con.use_offset = False
                # Sequential weights 1/1, 1/2, 1/3... compute exact dynamic average!
                con.influence = 1.0 / float(idx + 1)
            cam_target = mid
    elif isinstance(shot.target, str) and shot.target:
        cam_target = bpy.data.objects.get(shot.target) or default_target

    # If follow=True and we have a target object, parent camera to a follow rig
    # so shake and dolly operate cleanly in local offset space while following!
    if shot.follow and cam_target is not None:
        cam_rig = bpy.data.objects.new(name=f"AF_CamRig_{shot.name}", object_data=None)
        cam_rig.empty_display_size = 0.25
        cam_rig.empty_display_type = "CIRCLE"
        col.objects.link(cam_rig)

        follow_con = cam_rig.constraints.new(type="COPY_LOCATION")
        follow_con.target = cam_target
        follow_con.use_offset = False

        cam_obj.parent = cam_rig
        base_loc = Vector(shot.offset)
    else:
        cam_origin = cam_target.matrix_world.translation.copy() if cam_target else origin
        base_loc = cam_origin + Vector(shot.offset)

    cam_obj.location = base_loc

    # Aim Empty so camera tracks target (and optional bone) cleanly even during motion/shake
    aim_empty = bpy.data.objects.new(name=f"AF_Aim_{shot.name}", object_data=None)
    aim_empty.empty_display_size = 0.2
    aim_empty.empty_display_type = "PLAIN_AXES"
    col.objects.link(aim_empty)

    if cam_target is not None:
        aim_con = aim_empty.constraints.new(type="COPY_LOCATION")
        aim_con.target = cam_target
        if shot.bone and cam_target.type == "ARMATURE" and shot.bone in cam_target.pose.bones:
            aim_con.subtarget = shot.bone
            # When targeting a specific bone (e.g. head), keep target_offset relative to bone
            aim_con.use_offset = True
            aim_empty.location = Vector(shot.target_offset)
        else:
            aim_con.use_offset = True
            aim_empty.location = Vector(shot.target_offset)
    else:
        aim_empty.location = origin + Vector(shot.target_offset)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = aim_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Optional Depth of Field
    if shot.dof_fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = aim_empty
        cam_data.dof.aperture_fstop = float(shot.dof_fstop)

    # Snap Zoom keyframes on lens
    current_lens = shot.lens
    for zoom in sorted(shot.snap_zooms, key=lambda z: z.frame):
        anchor_f = max(1, zoom.frame - zoom.frames)
        cam_data.lens = current_lens
        cam_data.keyframe_insert(data_path="lens", frame=anchor_f)
        cam_data.lens = zoom.to_lens
        cam_data.keyframe_insert(data_path="lens", frame=zoom.frame)
        current_lens = zoom.to_lens

    # Dolly movement keyframes on location
    current_loc = base_loc.copy()
    for dolly in sorted(shot.dollies, key=lambda d: d.start):
        if shot.follow and cam_target is not None:
            dest_loc = Vector(dolly.to_offset)
        else:
            cam_origin = cam_target.matrix_world.translation.copy() if cam_target else origin
            dest_loc = cam_origin + Vector(dolly.to_offset)
        cam_obj.location = current_loc
        cam_obj.keyframe_insert(data_path="location", frame=dolly.start)
        cam_obj.location = dest_loc
        cam_obj.keyframe_insert(data_path="location", frame=dolly.end)
        current_loc = dest_loc

    # Camera Shake keyframes on location
    for shake in shot.shakes:
        rng = random.Random(shake.seed)
        span = max(1, shake.end - shake.start)
        cam_obj.location = current_loc
        cam_obj.keyframe_insert(data_path="location", frame=max(1, shake.start - 1))
        f = shake.start
        while f < shake.end:
            factor = (1.0 - (f - shake.start) / span) if shake.decay else 1.0
            dx = rng.uniform(-shake.amp, shake.amp) * factor
            dy = rng.uniform(-shake.amp, shake.amp) * factor * 0.4
            dz = rng.uniform(-shake.amp, shake.amp) * factor
            cam_obj.location = current_loc + Vector((dx, dy, dz))
            cam_obj.keyframe_insert(data_path="location", frame=f)
            f += shake.freq
        cam_obj.location = current_loc
        cam_obj.keyframe_insert(data_path="location", frame=shake.end)

    # Bind camera cut to timeline marker
    marker = scene.timeline_markers.new(
        name=f"{MARKER_PREFIX}{shot.name}",
        frame=shot.frame_start,
    )
    marker.camera = cam_obj
    return cam_obj


def apply_stage_to_scene(
    context: bpy.types.Context,
    stage_spec: StageSpec,
    target_obj: Optional[bpy.types.Object] = None,
) -> Tuple[int, int]:
    """Apply StageSpec (cameras + lighting) into `AnimForge_Stage` collection.

    Returns (cameras_created, lights_created).
    """
    scene = context.scene
    clear_stage(context)
    col = _get_or_create_stage_collection(scene)

    # Resolve origin from explicit target_name -> target_obj -> world origin
    resolved_target = None
    if stage_spec.target_name:
        resolved_target = bpy.data.objects.get(stage_spec.target_name)
    if resolved_target is None:
        resolved_target = target_obj
    origin = resolved_target.matrix_world.translation.copy() if resolved_target else Vector((0.0, 0.0, 0.0))

    lights_created = 0
    if stage_spec.lighting is not None:
        lights_created = _build_lighting(scene, col, stage_spec.lighting, origin)

    cameras_created = 0
    first_cam = None
    for shot in sorted(stage_spec.cameras, key=lambda c: c.frame_start):
        cam_obj = _build_camera(scene, col, shot, origin, default_target=resolved_target)
        if first_cam is None:
            first_cam = cam_obj
        cameras_created += 1

    if first_cam is not None:
        scene.camera = first_cam

    return cameras_created, lights_created
