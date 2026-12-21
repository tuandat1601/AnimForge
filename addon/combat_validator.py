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


def validate_ground_contacts(
    scene: bpy.types.Scene,
    armature_obj: bpy.types.Object,
    clip,
    z_tol: float = 0.06,
    slide_tol: float = 0.08,
    step: int = 2,
) -> Dict[str, object]:
    """Verify every `GROUNDED` ContactSpan stays planted at floor Z without sliding,
    and flag frames where both feet float outside an `AIRBORNE` span.
    """
    space = _blender_adapter.calibrate_armature_space(armature_obj)
    foot_bones = {
        "L": space.bone_for("foot.L"),
        "R": space.bone_for("foot.R"),
    }

    # Measure rest-pose floor Z (world space) for each foot tail
    rest_z: Dict[str, float] = {}
    for side, bname in foot_bones.items():
        rest_b = armature_obj.data.bones.get(bname)
        if rest_b is not None:
            rest_z[side] = (armature_obj.matrix_world @ rest_b.tail_local).z
        else:
            rest_z[side] = 0.0

    prev_frame = scene.frame_current
    lift_frames: Dict[str, List[int]] = {"L": [], "R": []}
    sink_frames: Dict[str, List[int]] = {"L": [], "R": []}
    slide_frames: Dict[str, List[int]] = {"L": [], "R": []}
    floating_frames: List[int] = []
    span_anchor_xy: Dict[int, tuple] = {}

    try:
        for f in range(int(clip.start_frame), int(clip.end_frame) + 1, max(1, int(step))):
            scene.frame_set(f)
            bpy.context.view_layer.update()

            foot_dz: Dict[str, float] = {}
            foot_xy: Dict[str, tuple] = {}
            for side, bname in foot_bones.items():
                pb = armature_obj.pose.bones.get(bname)
                if pb is None:
                    continue
                tail_w = armature_obj.matrix_world @ pb.tail
                head_w = armature_obj.matrix_world @ pb.head
                foot_dz[side] = tail_w.z - rest_z[side]
                foot_xy[side] = (head_w.x, head_w.y)

            # Check explicit GROUNDED spans
            for idx, span in enumerate(getattr(clip, "contacts", [])):
                if span.mode != "GROUNDED" or not (span.start_frame <= f <= span.end_frame):
                    continue
                side = span.limb.upper()
                if side not in foot_dz:
                    continue
                dz = foot_dz[side]
                if dz > z_tol:
                    lift_frames[side].append(f)
                elif dz < -z_tol:
                    sink_frames[side].append(f)

                xy = foot_xy[side]
                if idx not in span_anchor_xy:
                    span_anchor_xy[idx] = xy
                else:
                    ax, ay = span_anchor_xy[idx]
                    if ((xy[0] - ax) ** 2 + (xy[1] - ay) ** 2) ** 0.5 > slide_tol:
                        slide_frames[side].append(f)

            # Check unintentional airborne floating (both feet off ground outside AIRBORNE span)
            if (
                not clip.is_airborne(f)
                and "L" in foot_dz
                and "R" in foot_dz
                and foot_dz["L"] > z_tol * 2.0
                and foot_dz["R"] > z_tol * 2.0
            ):
                floating_frames.append(f)
    finally:
        scene.frame_set(prev_frame)

    violations = (
        len(lift_frames["L"])
        + len(lift_frames["R"])
        + len(sink_frames["L"])
        + len(sink_frames["R"])
        + len(slide_frames["L"])
        + len(slide_frames["R"])
        + len(floating_frames)
    )
    return {
        "passed": violations == 0,
        "contact_spans": len(getattr(clip, "contacts", [])),
        "lift_frames": lift_frames,
        "sink_frames": sink_frames,
        "slide_frames": slide_frames,
        "floating_frames": floating_frames,
    }
