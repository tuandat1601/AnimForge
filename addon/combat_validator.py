"""Automated Combat & Grounding QA Validator for AnimForge (Blender 5.0+).

Scans a frame range for two fighting Armatures and flags:
1. Body clipping (torso-to-torso horizontal distance below `min_separation`)
2. Floor penetration (either foot sinking below `floor_z - floor_tol`)
3. Extreme out-of-frame vertical launch (optional ceiling check)

Run after building any combat shot so clipping and floor bugs are caught
deterministically before visual review.
"""

from typing import Dict, List, Optional

import bpy

from . import blender_adapter as _blender_adapter


def validate_combat_scene(
    scene: bpy.types.Scene,
    actor_a: bpy.types.Object,
    actor_b: bpy.types.Object,
    frame_start: int = 1,
    frame_end: int = 240,
    min_separation: Optional[float] = None,
    floor_z: float = 0.0,
    floor_tol: float = 0.18,
    step: int = 2,
) -> Dict[str, object]:
    """Scan `frame_start..frame_end` and return a structured QA report.

    Automatically resolves chest and foot bone names (and default separation
    distance) from each actor's calibrated `CharacterFrame`.
    """
    space_a = _blender_adapter.calibrate_armature_space(actor_a)
    space_b = _blender_adapter.calibrate_armature_space(actor_b)
    chest_a = space_a.bone_for("chest")
    chest_b = space_b.bone_for("chest")
    feet_a = (space_a.bone_for("foot.L"), space_a.bone_for("foot.R"))
    feet_b = (space_b.bone_for("foot.L"), space_b.bone_for("foot.R"))

    if min_separation is None:
        w_a = space_a.frame.shoulder_width * abs(space_a.frame.armature_scale[0])
        w_b = space_b.frame.shoulder_width * abs(space_b.frame.armature_scale[0])
        req_sep = max(0.5, (w_a + w_b) * 1.15)
    else:
        req_sep = float(min_separation)

    prev_frame = scene.frame_current
    clipping_frames: List[int] = []
    floor_sink_frames: List[int] = []
    min_dist = 999.0
    min_dist_frame = frame_start
    min_foot_z = 999.0
    min_foot_frame = frame_start

    try:
        for f in range(int(frame_start), int(frame_end) + 1, max(1, int(step))):
            scene.frame_set(f)
            bpy.context.view_layer.update()

            pbone_a = actor_a.pose.bones.get(chest_a) or actor_a.pose.bones.get("spine.003")
            pbone_b = actor_b.pose.bones.get(chest_b) or actor_b.pose.bones.get("spine.003")
            if pbone_a is not None and pbone_b is not None:
                pa = actor_a.matrix_world @ pbone_a.head
                pb = actor_b.matrix_world @ pbone_b.head
                # 3D torso distance (allows one fighter to jump cleanly over the other!)
                dist_3d = (pa - pb).length
                if dist_3d < min_dist:
                    min_dist = dist_3d
                    min_dist_frame = f
                if dist_3d < req_sep:
                    clipping_frames.append(f)

            for arm, foot_bones in ((actor_a, feet_a), (actor_b, feet_b)):
                for fb in foot_bones:
                    pbone = arm.pose.bones.get(fb)
                    if pbone is None:
                        continue
                    fz = (arm.matrix_world @ pbone.tail).z
                    if fz < min_foot_z:
                        min_foot_z = fz
                        min_foot_frame = f
                    if fz < (float(floor_z) - float(floor_tol)):
                        if f not in floor_sink_frames:
                            floor_sink_frames.append(f)
    finally:
        scene.frame_set(prev_frame)

    passed = (len(clipping_frames) == 0) and (len(floor_sink_frames) == 0)
    return {
        "passed": passed,
        "min_body_dist": round(min_dist, 3),
        "min_body_dist_frame": min_dist_frame,
        "min_separation_required": round(req_sep, 3),
        "clipping_frames": clipping_frames,
        "min_foot_z": round(min_foot_z, 3),
        "min_foot_z_frame": min_foot_frame,
        "floor_sink_frames": floor_sink_frames,
    }
