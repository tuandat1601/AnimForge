"""Blender 5.1+ FX Adapter for AnimForge (Stylized Procedural VFX & Asset Spawner).

Isolated from `blender_adapter.py` and `stage_adapter.py` so FX remains 100% optional.
All generated FX objects live inside the `AnimForge_FX` collection so re-applying
or clearing never touches user meshes, armatures, lights, or cameras.
"""

import importlib.util
import math
from pathlib import Path
from typing import List, Optional, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .core.fx_dsl import FX
from .core.fx_ir import ColorRGB, FxEvent, FxSpec

FX_COLLECTION_NAME = "AnimForge_FX"


def load_fx_from_file(script_path: Path) -> FxSpec:
    """Load and execute an FX Python script defining `build_fx(fx)`."""
    if not script_path.exists():
        raise FileNotFoundError(f"FX script not found: {script_path}")

    spec = importlib.util.spec_from_file_location("animforge_user_fx", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load FX script: {script_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    build_fn = getattr(module, "build_fx", None)
    if not callable(build_fn):
        raise AttributeError(f"FX script '{script_path.name}' must define `def build_fx(fx):`")

    fx = FX()
    build_fn(fx)
    return fx.spec


def _get_or_create_fx_collection(scene: bpy.types.Scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(FX_COLLECTION_NAME)
    if col is None:
        col = bpy.data.collections.new(FX_COLLECTION_NAME)
        scene.collection.children.link(col)
    elif col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def clear_fx(context: bpy.types.Context) -> int:
    """Remove all objects and orphan meshes/materials created in `AnimForge_FX`."""
    removed = 0
    col = bpy.data.collections.get(FX_COLLECTION_NAME)
    if col is None:
        return 0

    for obj in list(col.objects):
        data = obj.data
        mats = list(data.materials) if (data is not None and hasattr(data, "materials")) else []
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0 and isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)
        for mat in mats:
            if mat is not None and mat.users == 0 and mat.name.startswith("AF_FX_Mat_"):
                bpy.data.materials.remove(mat)
        removed += 1

    return removed


def _make_emission_material(name: str, color: ColorRGB, strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=f"AF_FX_Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    if nt is None:
        return mat

    nt.nodes.clear()
    out_node = nt.nodes.new(type="ShaderNodeOutputMaterial")
    emit_node = nt.nodes.new(type="ShaderNodeEmission")
    emit_node.inputs[0].default_value = (color[0], color[1], color[2], 1.0)
    emit_node.inputs[1].default_value = strength
    nt.links.new(emit_node.outputs[0], out_node.inputs[0])

    # Viewport solid-mode color so FX is visible even without Material Preview
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    return mat


def _build_shockwave_mesh(name: str, segments: int = 32) -> bpy.types.Mesh:
    """Flat expanding ring mesh (outer radius 1.0, inner radius 0.72)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    outer_verts = []
    inner_verts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        outer_verts.append(bm.verts.new((ca * 1.0, sa * 1.0, 0.0)))
        inner_verts.append(bm.verts.new((ca * 0.72, sa * 0.72, 0.0)))

    for i in range(segments):
        nxt = (i + 1) % segments
        bm.faces.new((inner_verts[i], outer_verts[i], outer_verts[nxt], inner_verts[nxt]))

    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _build_hit_flash_mesh(name: str, points: int = 8) -> bpy.types.Mesh:
    """Sharp stylized starburst polygon for comic/anime impact flashes."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    center = bm.verts.new((0.0, 0.0, 0.0))
    ring = []
    total = points * 2
    for i in range(total):
        ang = 2.0 * math.pi * i / total
        r = 1.0 if (i % 2 == 0) else 0.28
        ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, 0.0)))

    for i in range(total):
        nxt = (i + 1) % total
        bm.faces.new((center, ring[i], ring[nxt]))

    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _build_slash_mesh(name: str, segments: int = 16) -> bpy.types.Mesh:
    """Tapered crescent arc ribbon for sword/punch slash trails."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    outer = []
    inner = []
    start_ang = -math.radians(75.0)
    end_ang = math.radians(75.0)

    for i in range(segments + 1):
        t = i / segments
        ang = start_ang + (end_ang - start_ang) * t
        taper = math.sin(math.pi * t)  # 0 at tips, 1 at center
        r_out = 1.0
        r_in = 1.0 - 0.36 * taper
        ca, sa = math.cos(ang), math.sin(ang)
        outer.append(bm.verts.new((ca * r_out, sa * r_out, 0.0)))
        inner.append(bm.verts.new((ca * r_in, sa * r_in, 0.0)))

    for i in range(segments):
        bm.faces.new((inner[i], outer[i], outer[i + 1], inner[i + 1]))

    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _build_puff_mesh(name: str) -> bpy.types.Mesh:
    """Cluster of 3 overlapping low-poly icospheres for stylized smoke/dust puffs."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    blobs = [
        ((0.0, 0.0, 0.0), 0.45),
        ((0.32, 0.14, 0.12), 0.32),
        ((-0.28, -0.1, 0.18), 0.30),
    ]
    for offset, radius in blobs:
        bmesh.ops.create_icosphere(
            bm,
            subdivisions=2,
            radius=radius,
            matrix=Matrix.Translation(offset),
        )
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _key_visibility(obj: bpy.types.Object, start_f: int, end_f: int) -> None:
    """Show object only on `[start_f, end_f)` in both viewport and render."""
    pre_f = max(0, start_f - 1)
    for prop in ("hide_viewport", "hide_render"):
        setattr(obj, prop, True)
        obj.keyframe_insert(data_path=prop, frame=pre_f)
        setattr(obj, prop, False)
        obj.keyframe_insert(data_path=prop, frame=start_f)
        setattr(obj, prop, True)
        obj.keyframe_insert(data_path=prop, frame=end_f)


def _resolve_event_position(
    scene: bpy.types.Scene,
    target_obj: Optional[bpy.types.Object],
    event: FxEvent,
) -> Vector:
    """Sample world position of `event.at_bone` at `event.frame`, or fallback to target origin."""
    base = Vector((0.0, 0.0, 0.0))
    if target_obj is not None:
        if event.at_bone and target_obj.type == "ARMATURE":
            pbone = target_obj.pose.bones.get(event.at_bone)
            if pbone is not None:
                scene.frame_set(event.frame)
                base = target_obj.matrix_world @ pbone.tail
            else:
                base = target_obj.matrix_world.translation.copy()
        else:
            base = target_obj.matrix_world.translation.copy()

    return base + Vector(event.offset)


def _animate_procedural_fx(obj: bpy.types.Object, event: FxEvent, base_rot: Euler) -> None:
    start_f = event.frame
    end_f = event.frame + event.duration
    mid_f = start_f + max(1, event.duration // 3)
    s = event.scale

    _key_visibility(obj, start_f, end_f)

    if event.kind == "shockwave":
        obj.scale = (0.1 * s, 0.1 * s, 0.1 * s)
        obj.keyframe_insert(data_path="scale", frame=start_f)
        obj.scale = (s * 1.15, s * 1.15, s * 1.15)
        obj.keyframe_insert(data_path="scale", frame=end_f - 1)
        obj.scale = (0.01, 0.01, 0.01)
        obj.keyframe_insert(data_path="scale", frame=end_f)

    elif event.kind == "hit_flash":
        obj.scale = (0.2 * s, 0.2 * s, 0.2 * s)
        obj.keyframe_insert(data_path="scale", frame=start_f)
        obj.scale = (s, s, s)
        obj.keyframe_insert(data_path="scale", frame=min(start_f + 2, end_f - 1))
        obj.scale = (0.05 * s, 0.05 * s, 0.05 * s)
        obj.keyframe_insert(data_path="scale", frame=end_f)

        obj.rotation_euler = base_rot
        obj.keyframe_insert(data_path="rotation_euler", frame=start_f)
        spin = Euler((base_rot.x, base_rot.y, base_rot.z + math.radians(35.0)), "XYZ")
        obj.rotation_euler = spin
        obj.keyframe_insert(data_path="rotation_euler", frame=end_f)

    elif event.kind == "slash":
        obj.scale = (0.5 * s, 0.5 * s, 0.5 * s)
        obj.keyframe_insert(data_path="scale", frame=start_f)
        obj.scale = (s, s, s)
        obj.keyframe_insert(data_path="scale", frame=mid_f)
        obj.scale = (0.05 * s, 0.05 * s, 0.05 * s)
        obj.keyframe_insert(data_path="scale", frame=end_f)

        start_rot = Euler((base_rot.x, base_rot.y, base_rot.z - math.radians(40.0)), "XYZ")
        end_rot = Euler((base_rot.x, base_rot.y, base_rot.z + math.radians(55.0)), "XYZ")
        obj.rotation_euler = start_rot
        obj.keyframe_insert(data_path="rotation_euler", frame=start_f)
        obj.rotation_euler = end_rot
        obj.keyframe_insert(data_path="rotation_euler", frame=end_f)

    elif event.kind == "puff":
        obj.scale = (0.15 * s, 0.15 * s, 0.15 * s)
        obj.keyframe_insert(data_path="scale", frame=start_f)
        obj.scale = (s, s, s)
        obj.keyframe_insert(data_path="scale", frame=mid_f)
        obj.scale = (0.05 * s, 0.05 * s, 0.05 * s)
        obj.keyframe_insert(data_path="scale", frame=end_f)

        start_loc = obj.location.copy()
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.location = start_loc + Vector((0.0, 0.0, 0.35 * s))
        obj.keyframe_insert(data_path="location", frame=end_f)


def _spawn_blend_asset(
    col: bpy.types.Collection,
    event: FxEvent,
    pos: Vector,
    base_rot: Euler,
    workspace_dir: Optional[Path],
) -> List[bpy.types.Object]:
    if not event.asset_path:
        return []

    candidate = Path(event.asset_path)
    if not candidate.is_absolute() and workspace_dir is not None:
        candidate = workspace_dir / "fx_assets" / event.asset_path
    if not candidate.exists():
        raise FileNotFoundError(f"FX asset .blend not found: {candidate}")

    spawned: List[bpy.types.Object] = []
    with bpy.data.libraries.load(str(candidate), link=False) as (data_from, data_to):
        if event.asset_object:
            if event.asset_object in data_from.objects:
                data_to.objects = [event.asset_object]
            else:
                raise ValueError(
                    f"Object '{event.asset_object}' not found in {candidate.name}"
                )
        else:
            data_to.objects = list(data_from.objects)

    for obj in data_to.objects:
        if obj is None:
            continue
        col.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = base_rot
        obj.scale = (event.scale, event.scale, event.scale)
        _key_visibility(obj, event.frame, event.frame + event.duration)
        spawned.append(obj)

    return spawned


def apply_fx_to_scene(
    context: bpy.types.Context,
    fx_spec: FxSpec,
    target_obj: Optional[bpy.types.Object] = None,
    workspace_dir: Optional[Path] = None,
) -> int:
    """Build procedural stylized VFX & spawned assets into `AnimForge_FX` collection.

    Returns total number of FX objects created.
    """
    scene = context.scene
    original_frame = scene.frame_current

    clear_fx(context)
    col = _get_or_create_fx_collection(scene)

    resolved_target = None
    if fx_spec.target_name:
        resolved_target = bpy.data.objects.get(fx_spec.target_name)
    if resolved_target is None:
        resolved_target = target_obj

    created = 0
    for event in fx_spec.events:
        pos = _resolve_event_position(scene, resolved_target, event)
        base_rot = Euler(tuple(math.radians(a) for a in event.rot), "XYZ")

        if event.kind == "spawn":
            spawned = _spawn_blend_asset(col, event, pos, base_rot, workspace_dir)
            created += len(spawned)
            continue

        if event.kind == "shockwave":
            mesh = _build_shockwave_mesh(event.name)
        elif event.kind == "hit_flash":
            mesh = _build_hit_flash_mesh(event.name)
        elif event.kind == "slash":
            mesh = _build_slash_mesh(event.name)
        elif event.kind == "puff":
            mesh = _build_puff_mesh(event.name)
        else:
            raise ValueError(f"Unknown FX kind '{event.kind}'")

        mat = _make_emission_material(event.name, event.color, event.emission)
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(name=event.name, object_data=mesh)
        col.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = base_rot
        _animate_procedural_fx(obj, event, base_rot)
        created += 1

    scene.frame_set(original_frame)
    return created
