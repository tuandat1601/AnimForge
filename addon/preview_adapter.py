"""Fast Blender Workbench Preview Contact-Sheet Renderer for AnimForge.

Renders a compact 2x2 contact sheet (4 keyframes for animation, or 4 camera
angles for model/rig inspection) using `BLENDER_WORKBENCH` in ~1-2 seconds.
Designed for AI visual self-verification (checking axis flips, broken limbs,
floating/sinking feet, reversed facing) and 1-click N-Panel inspection.

Zero external dependencies: composites tiles and draws crisp 5x7 pixel labels
directly via Blender's bundled `numpy` and `bpy.data.images`.
"""

from __future__ import annotations

import math
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bpy
import numpy as np
from mathutils import Vector

from . import blender_adapter as adapter


# Compact 5x7 bitmap font for uppercase letters, digits, and punctuation
_FONT_5X7: Dict[str, Tuple[str, ...]] = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _draw_label(
    img_rgba: np.ndarray,
    text: str,
    x: int = 8,
    y_from_top: int = 8,
    scale: int = 2,
) -> None:
    """Draw a high-contrast label onto a bottom-up RGBA float32 image array (H, W, 4)."""
    h, w, _ = img_rgba.shape
    text = text.upper()
    char_w = 6 * scale
    char_h = 7 * scale
    pad = 4 * scale
    box_w = min(w - x, len(text) * char_w + pad * 2)
    box_h = char_h + pad * 2

    # Convert top-down coordinates to Blender's bottom-up image coordinates
    y_top = h - 1 - y_from_top
    y_bot = max(0, y_top - box_h + 1)
    x_end = min(w, x + box_w)

    # Dark semi-opaque badge background
    img_rgba[y_bot : y_top + 1, x:x_end, :3] *= 0.25
    img_rgba[y_bot : y_top + 1, x:x_end, 3] = 1.0

    cursor_x = x + pad
    text_top = y_top - pad
    for ch in text:
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for row_idx, row_bits in enumerate(glyph):
            for col_idx, bit in enumerate(row_bits):
                if bit != "1":
                    continue
                px0 = cursor_x + col_idx * scale
                px1 = min(w, px0 + scale)
                py1 = text_top - row_idx * scale + 1
                py0 = max(0, py1 - scale)
                if px0 < w and py0 < py1:
                    img_rgba[py0:py1, px0:px1, 0] = 1.0
                    img_rgba[py0:py1, px0:px1, 1] = 0.95
                    img_rgba[py0:py1, px0:px1, 2] = 0.35
                    img_rgba[py0:py1, px0:px1, 3] = 1.0
        cursor_x += char_w
        if cursor_x >= w - pad:
            break


def _is_object_visible(obj: bpy.types.Object) -> bool:
    if obj.hide_viewport or obj.hide_render:
        return False
    try:
        return bool(obj.visible_get())
    except Exception:
        return True


def find_primary_armature(context: bpy.types.Context) -> Optional[bpy.types.Object]:
    """Return active visible armature, or the best visible armature in the scene."""
    active = adapter.get_active_armature(context)
    if active is not None and _is_object_visible(active):
        return active

    candidates: List[bpy.types.Object] = []
    for obj in context.scene.objects:
        if obj.type == "ARMATURE" and _is_object_visible(obj):
            candidates.append(obj)
    if not candidates:
        for obj in context.scene.objects:
            if obj.type == "ARMATURE":
                return obj
        return None
    # Prefer the visible armature closest to world origin
    candidates.sort(key=lambda o: o.matrix_world.translation.length)
    return candidates[0]


def _collect_target_meshes(
    context: bpy.types.Context,
    armature_obj: Optional[bpy.types.Object],
) -> List[bpy.types.Object]:
    """Return visible mesh objects bound to `armature_obj`, or all visible scene meshes."""
    meshes: List[bpy.types.Object] = []
    if armature_obj is not None:
        for obj in context.scene.objects:
            if obj.type != "MESH" or not _is_object_visible(obj):
                continue
            if obj.display_type in ("WIRE", "BOUNDS"):
                continue
            if obj.name.startswith(("_AF_", "AF_")):
                continue
            is_bound = obj.parent == armature_obj or any(
                m.type == "ARMATURE" and m.object == armature_obj for m in obj.modifiers
            )
            if is_bound:
                meshes.append(obj)
    if not meshes:
        for obj in context.scene.objects:
            if obj.type == "MESH" and _is_object_visible(obj):
                if obj.display_type not in ("WIRE", "BOUNDS") and not obj.name.startswith(("_AF_", "AF_")):
                    meshes.append(obj)
    return meshes


def _compute_world_bounds(
    context: bpy.types.Context,
    armature_obj: Optional[bpy.types.Object],
) -> Tuple[Vector, Vector]:
    """Compute world-space (min_v, max_v) across target meshes (or armature fallback)."""
    depsgraph = context.evaluated_depsgraph_get()
    targets = _collect_target_meshes(context, armature_obj)
    if not targets and armature_obj is not None:
        targets = [armature_obj]

    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    found = False

    for obj in targets:
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            wc = eval_obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
            found = True

    if not found:
        return Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.8))
    return mins, maxs


def _get_forward_vector(armature_obj: Optional[bpy.types.Object]) -> Vector:
    """Return unit world-space forward direction (+X/-X/+Y/-Y) using calibrated RigSpace."""
    if armature_obj is not None:
        try:
            space = adapter.calibrate_armature_space(armature_obj)
            fwd_local = Vector(space.forward_vec)
            fwd_world = (armature_obj.matrix_world.to_3x3() @ fwd_local)
            fwd_world.z = 0.0
            if fwd_world.length > 1e-4:
                return fwd_world.normalized()
        except Exception:
            pass
    # Blender default character facing is -Y
    return Vector((0.0, -1.0, 0.0))


def _aim_camera(
    cam_obj: bpy.types.Object,
    center: Vector,
    radius: float,
    forward_xy: Vector,
    azimuth_deg: float,
    elevation_deg: float = 12.0,
) -> None:
    """Position and aim `cam_obj` around `center` relative to the character's forward direction."""
    # Azimuth 0 = directly in front of character; +90 = character's right side; 180 = back
    right_xy = Vector((-forward_xy.y, forward_xy.x, 0.0)).normalized()
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)

    horiz_dir = (forward_xy * math.cos(az) + right_xy * math.sin(az)).normalized()
    view_dir = (horiz_dir * math.cos(el) + Vector((0.0, 0.0, math.sin(el)))).normalized()

    fov = cam_obj.data.angle
    dist = max(radius * 1.45 / max(math.tan(fov * 0.5), 0.2), 1.0)

    cam_obj.location = center + view_dir * dist
    direction = center - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_ground_reference(
    collection: bpy.types.Collection,
    center_xy: Vector,
    size: float,
) -> bpy.types.Object:
    """Create a temporary thin ground plane at Z=0 so floating/sinking feet are obvious."""
    half = max(size * 1.6, 1.5)
    verts = [
        (center_xy.x - half, center_xy.y - half, 0.0),
        (center_xy.x + half, center_xy.y - half, 0.0),
        (center_xy.x + half, center_xy.y + half, 0.0),
        (center_xy.x - half, center_xy.y + half, 0.0),
    ]
    mesh = bpy.data.meshes.new("_AF_PreviewGroundMesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new("_AF_PreviewGround", mesh)
    obj.color = (0.14, 0.16, 0.20, 1.0)
    collection.objects.link(obj)
    return obj


def _pick_default_frames(start_f: int, end_f: int) -> List[int]:
    """Choose 4 evenly spread key frames across [start_f, end_f]."""
    if end_f <= start_f:
        return [start_f, start_f, start_f, start_f]
    span = end_f - start_f
    return [
        start_f,
        start_f + round(span * 0.33),
        start_f + round(span * 0.66),
        end_f,
    ]


def _render_tile_rgba(scene: bpy.types.Scene, tmp_path: Path, tile_size: int) -> np.ndarray:
    """Render current scene camera to `tmp_path` and return bottom-up float32 (H, W, 4)."""
    scene.render.filepath = str(tmp_path)
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(str(tmp_path), check_existing=False)
    try:
        w, h = img.size[0], img.size[1]
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        rgba = arr.reshape((h, w, 4))
        # Composite transparent sky onto a clean neutral dark-slate backdrop
        bg = np.array([0.16, 0.18, 0.22], dtype=np.float32)
        alpha = rgba[:, :, 3:4]
        rgba[:, :, :3] = rgba[:, :, :3] * alpha + bg * (1.0 - alpha)
        rgba[:, :, 3] = 1.0
        return rgba
    finally:
        bpy.data.images.remove(img)


def _save_rgba_png(arr: np.ndarray, out_path: Path) -> Path:
    """Save a bottom-up float32 (H, W, 4) array to PNG via Blender's image writer."""
    h, w, _ = arr.shape
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = bpy.data.images.new("_AF_PreviewSheet", width=w, height=h, alpha=True)
    try:
        img.pixels.foreach_set(arr.ravel())
        img.filepath_raw = str(out_path)
        img.file_format = "PNG"
        img.save()
    finally:
        bpy.data.images.remove(img)
    return out_path


_ANGLE_PRESETS: Dict[str, Tuple[float, float]] = {
    "front": (0.0, 8.0),
    "three_quarter": (38.0, 14.0),
    "side": (90.0, 8.0),
    "back": (180.0, 12.0),
}


def render_preview_sheet(
    context: bpy.types.Context,
    out_path: Path,
    armature_obj: Optional[bpy.types.Object] = None,
    mode: str = "anim",
    frames: Optional[Sequence[int]] = None,
    angle: str = "three_quarter",
    tile_size: int = 384,
) -> Dict[str, object]:
    """Render a 2x2 Workbench contact sheet and restore all scene state afterwards.

    Args:
        mode:
            - ``"anim"``: 4 keyframes from the active timeline/action at ``angle``
              (default ``"three_quarter"``).
            - ``"turntable"``: 4 camera angles (Front, Side, Back, 3/4) on the
              current/first frame.
        frames: Optional list of 4 frame numbers (used in ``"anim"`` mode).
        angle: Camera preset for ``"anim"`` mode (``front``, ``three_quarter``,
            ``side``, ``back``).
        tile_size: Width & height of each tile in pixels (output sheet is 2x2).
    """
    scene = context.scene
    if armature_obj is None:
        armature_obj = find_primary_armature(context)

    # Snapshot scene settings so we leave the user's file untouched
    orig_engine = scene.render.engine
    orig_res_x = scene.render.resolution_x
    orig_res_y = scene.render.resolution_y
    orig_res_pct = scene.render.resolution_percentage
    orig_filepath = scene.render.filepath
    orig_file_format = scene.render.image_settings.file_format
    orig_color_mode = scene.render.image_settings.color_mode
    orig_film_transparent = scene.render.film_transparent
    orig_camera = scene.camera
    orig_frame = scene.frame_current
    orig_shading_light = scene.display.shading.light
    orig_shading_color = scene.display.shading.color_type
    orig_shading_cavity = scene.display.shading.show_cavity
    orig_shading_shadows = scene.display.shading.show_shadows
    orig_shading_backface = scene.display.shading.show_backface_culling
    orig_aa = scene.display.render_aa

    cam_data = bpy.data.cameras.new("_AF_PreviewCamData")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("_AF_PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    ground_obj: Optional[bpy.types.Object] = None

    try:
        # Configure fast Workbench render
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.render.resolution_x = tile_size
        scene.render.resolution_y = tile_size
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.film_transparent = True
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "OBJECT"
        scene.display.shading.show_cavity = True
        scene.display.shading.show_shadows = False
        scene.display.shading.show_backface_culling = False
        scene.display.render_aa = "FXAA"
        scene.camera = cam_obj

        # Measure bounds & forward axis on start frame
        base_frame = frames[0] if frames else scene.frame_start
        scene.frame_set(base_frame)
        mins, maxs = _compute_world_bounds(context, armature_obj)
        center = (mins + maxs) * 0.5
        extent = maxs - mins
        radius = max(extent.x, extent.y, extent.z, 0.5) * 0.58
        forward_xy = _get_forward_vector(armature_obj)

        ground_obj = _create_ground_reference(
            scene.collection, Vector((center.x, center.y, 0.0)), max(extent.x, extent.y, extent.z)
        )

        # Build the 4-shot plan: list of (frame, azimuth_deg, elevation_deg, label)
        shots: List[Tuple[int, float, float, str]] = []
        if mode == "turntable":
            f0 = frames[0] if frames else orig_frame
            shots = [
                (f0, 0.0, 8.0, "FRONT"),
                (f0, 90.0, 8.0, "SIDE R"),
                (f0, 180.0, 10.0, "BACK"),
                (f0, 38.0, 16.0, "3/4"),
            ]
        else:
            chosen = list(frames[:4]) if frames else _pick_default_frames(scene.frame_start, scene.frame_end)
            while len(chosen) < 4:
                chosen.append(chosen[-1])
            az, el = _ANGLE_PRESETS.get(angle, _ANGLE_PRESETS["three_quarter"])
            for idx, f_num in enumerate(chosen):
                shots.append((int(f_num), az, el, f"F{int(f_num):02d}"))

        tiles: List[np.ndarray] = []
        with tempfile.TemporaryDirectory(prefix="af_prev_") as tmpdir:
            tmp_file = Path(tmpdir) / "tile.png"
            for f_num, az, el, label in shots:
                scene.frame_set(f_num)
                _aim_camera(cam_obj, center, radius, forward_xy, az, el)
                tile = _render_tile_rgba(scene, tmp_file, tile_size)
                _draw_label(tile, label, x=8, y_from_top=8, scale=2)
                tiles.append(tile)

        # Composite 2x2 grid with a 4px divider border
        border = 4
        sheet_h = tile_size * 2 + border
        sheet_w = tile_size * 2 + border
        sheet = np.zeros((sheet_h, sheet_w, 4), dtype=np.float32)
        sheet[:, :, :3] = 0.08
        sheet[:, :, 3] = 1.0

        # Bottom-up coordinates: top row is [tile_size + border : sheet_h]
        sheet[tile_size + border :, :tile_size] = tiles[0]
        sheet[tile_size + border :, tile_size + border :] = tiles[1]
        sheet[:tile_size, :tile_size] = tiles[2]
        sheet[:tile_size, tile_size + border :] = tiles[3]

        saved = _save_rgba_png(sheet, out_path)
        return {
            "preview_path": str(saved),
            "mode": mode,
            "frames": [s[0] for s in shots],
            "labels": [s[3] for s in shots],
            "bounds_min": [round(mins.x, 3), round(mins.y, 3), round(mins.z, 3)],
            "bounds_max": [round(maxs.x, 3), round(maxs.y, 3), round(maxs.z, 3)],
            "forward": [round(forward_xy.x, 2), round(forward_xy.y, 2)],
        }
    finally:
        # Remove temporary helpers
        if ground_obj is not None:
            mesh_data = ground_obj.data
            bpy.data.objects.remove(ground_obj, do_unlink=True)
            if mesh_data and mesh_data.users == 0:
                bpy.data.meshes.remove(mesh_data)
        bpy.data.objects.remove(cam_obj, do_unlink=True)
        if cam_data.users == 0:
            bpy.data.cameras.remove(cam_data)

        # Restore scene state
        scene.render.engine = orig_engine
        scene.render.resolution_x = orig_res_x
        scene.render.resolution_y = orig_res_y
        scene.render.resolution_percentage = orig_res_pct
        scene.render.filepath = orig_filepath
        scene.render.image_settings.file_format = orig_file_format
        scene.render.image_settings.color_mode = orig_color_mode
        scene.render.film_transparent = orig_film_transparent
        scene.camera = orig_camera
        scene.display.shading.light = orig_shading_light
        scene.display.shading.color_type = orig_shading_color
        scene.display.shading.show_cavity = orig_shading_cavity
        scene.display.shading.show_shadows = orig_shading_shadows
        scene.display.shading.show_backface_culling = orig_shading_backface
        scene.display.render_aa = orig_aa
        scene.frame_set(orig_frame)
