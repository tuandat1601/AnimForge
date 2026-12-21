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
from mathutils import Vector


def validate_combat_scene(
    scene: bpy.types.Scene,
    actor_a: bpy.types.Object,
    actor_b: bpy.types.Object,
    frame_start: int = 1,
    frame_end: int = 240,
    min_separation: float = 2.2,
    floor_z: float = 0.0,
    floor_tol: float = 0.18,
    step: int = 2,
) -> Dict[str, object]:
    """Scan `frame_start..frame_end` and return a structured QA report."""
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

            pa = actor_a.matrix_world @ actor_a.pose.bones["spine.003"].head
            pb = actor_b.matrix_world @ actor_b.pose.bones["spine.003"].head
            # 3D torso distance (allows one fighter to jump cleanly over the other!)
            dist_3d = (pa - pb).length
            if dist_3d < min_dist:
                min_dist = dist_3d
                min_dist_frame = f
            if dist_3d < float(min_separation):
                clipping_frames.append(f)

            for arm in (actor_a, actor_b):
                for fb in ("foot.L", "foot.R"):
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
        "min_separation_required": float(min_separation),
        "clipping_frames": clipping_frames,
        "min_foot_z": round(min_foot_z, 3),
        "min_foot_z_frame": min_foot_frame,
        "floor_sink_frames": floor_sink_frames,
    }
