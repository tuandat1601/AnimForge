"""Elf vs Sleigh — 10-Second Stick-Nodes / Sakuga 3D Combat Showcase (240f @ 24fps).

Run via headless Blender (or Blender Script Editor) to generate:
  workspace/elf_vs_sleigh_combat.blend

Features:
- 4-Limb IK + Pole Targets (`IK_Foot.L/R`, `IK_Hand.L/R`) on both `metarig.003` (elf)
  and `metarig.004` (sleigh), kept live in the `.blend` for interactive tweaking.
- 5-Beat Combat Choreography (10.0s @ 24fps) with synchronized Global Hitstop:
    Beat 1 (1..36):   Guard stance + Elf explosive Dash
    Beat 2 (37..84):  Jab -> Cross -> Block (2f hitstop) -> Low Sweep + Sleigh Jump Dodge
    Beat 3 (85..144): Sleigh Shoulder Bash -> Massive Uppercut Launch (3f hitstop)
    Beat 4 (145..196): Mid-air Flip Recovery -> Spinning Kick vs Counter Punch CLASH (4f hitstop)
    Beat 5 (197..240): Knockback Floor Slide (IK feet braced at Z=0) + Final Hero Stance
- Multi-camera Timeline Cuts (`AnimForge_Stage`), dramatic Rim Lighting, and Stylized VFX (`AnimForge_FX`).
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from addon import blender_adapter as ba
from addon import combat_validator
from addon import fx_adapter
from addon import ik_adapter as ika
from addon import stage_adapter
from addon.core.dsl import Rig
from addon.core.fx_dsl import FX
from addon.core.stage_dsl import Stage

SRC_BLEND = Path(
    "/Users/tuandat/.gemini/antigravity/brain/df5247a6-0180-4508-bd5c-9310128d720d/.user_uploaded/media_1797835740892_2b8dfc0d.blend"
)
OUT_BLEND = REPO_ROOT / "workspace" / "elf_vs_sleigh_combat.blend"

# Exact floor-grounded base Z for each rig (measured from stage.blend mesh bottom)
ELF_GROUND_Z = 3.44
SLEIGH_GROUND_Z = 2.84


def ik_loc(left: float = 0.0, fwd: float = 0.0, up: float = 0.0):
    """Convert intuitive (left +X, forward -Y, up +Z) offsets into IK bone local XYZ.

    Because IK target bones are created pointing straight +Z with roll=0:
      bone +X = Armature +X (left)
      bone +Y = Armature +Z (up)
      bone +Z = Armature -Y (forward)
    """
    return (float(left), float(up), float(fwd))


def key_obj_xform(obj, frame: int, loc=None, rot_z_deg=None, interp="BEZIER"):
    """Keyframe Object world location & Z rotation cleanly."""
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=int(frame))
    if rot_z_deg is not None:
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        obj.keyframe_insert(data_path="rotation_euler", frame=int(frame))

    ad = obj.animation_data
    if ad and ad.action and ad.action_slot:
        from bpy_extras import anim_utils

        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        if cb:
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == int(frame):
                        kp.interpolation = interp


def isolate_combat_collections():
    """Hide unrelated NPC collections so only elf, sleigh, and combat arena are visible."""
    keep = {"Scene Collection", "npc", "elf", "sleigh", "AnimForge_Stage", "AnimForge_FX", "Combat_Arena"}

    def walk(lc):
        if lc.name in keep:
            lc.exclude = False
            lc.hide_viewport = False
        else:
            lc.exclude = True
        for ch in lc.children:
            walk(ch)

    walk(bpy.context.view_layer.layer_collection)

    # Unhide elf & sleigh collections + all their child meshes for both viewport AND render!
    for cname in ("npc", "elf", "sleigh"):
        col = bpy.data.collections.get(cname)
        if col is not None:
            col.hide_viewport = False
            col.hide_render = False
            for obj in col.objects:
                obj.hide_viewport = False
                obj.hide_render = False
                obj.hide_set(False)

    # Hide loose clutter meshes in Scene Collection (including Cylinder.008 in npc)
    npc_col = bpy.data.collections.get("npc")
    if npc_col:
        for obj in npc_col.objects:
            obj.hide_viewport = True
            obj.hide_render = True

    for obj in list(bpy.context.scene.collection.objects):
        if obj.type in {"MESH", "CAMERA"}:
            obj.hide_viewport = True
            obj.hide_render = True


def build_combat_arena():
    """Create a dark stylized arena floor at Z=0.0 so combat footing & shadows pop."""
    col = bpy.data.collections.get("Combat_Arena")
    if col is None:
        col = bpy.data.collections.new("Combat_Arena")
        bpy.context.scene.collection.children.link(col)

    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "AF_Combat_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col.objects.link(floor)

    mat = bpy.data.materials.new("AF_Arena_Floor_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.045, 0.055, 0.08, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.55
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
    floor.data.materials.append(mat)
    return floor


def build_elf_rig_clip() -> Rig:
    """Build 240-frame IK + Torso combat animation for `elf` (metarig.003)."""
    rig = Rig("gibbson")
    rig.action("Elf_Combat_10s", fps=24, frames=240, style="gibbson")
    # Real clenched combat fists from frame 1 (core DSL hand_pose preset!)
    rig.hand_pose("BOTH", "fist", 1)

    # Helper to pose guard stance cleanly
    def guard(f, crouch=0.35, lean=12.0, interp="BEZIER"):
        rig.key("spine", f, rot=(0, -18, 0), loc=(0.0, -crouch, -crouch * 0.2), interp=interp)
        rig.key("spine.001", f, rot=(lean, 10, 0), interp=interp)
        rig.key("spine.003", f, rot=(lean, 14, 0), scale=(1, 1, 1), interp=interp)
        rig.key("spine.006", f, rot=(-lean * 1.1, -6, 0), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=0.65, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=-0.55, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.25, fwd=1.15, up=-0.20), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.15, fwd=0.85, up=-0.35), interp=interp)

    # --- BEAT 1 (1..36): Guard -> Coil -> Explosive Dash ---
    guard(1, crouch=0.35, lean=12)
    guard(16, crouch=0.45, lean=16)
    # Coil low before dash (f22) — clean forward sprinter crouch, hands tucked near hips
    rig.key("spine", 22, rot=(0, 0, 0), loc=(0.0, -0.75, -0.18))
    rig.key("spine.001", 22, rot=(28, 0, 0))
    rig.key("spine.003", 22, rot=(24, 0, 0), scale=(1.08, 0.92, 1.08))
    rig.key("spine.006", 22, rot=(-36, 0, 0))
    rig.key("IK_Foot.L", 22, loc=ik_loc(left=0.25, fwd=0.70, up=0.0))
    rig.key("IK_Foot.R", 22, loc=ik_loc(left=-0.25, fwd=-0.65, up=0.0))
    rig.key("IK_Hand.L", 22, loc=ik_loc(left=-1.20, fwd=0.55, up=-0.65))
    rig.key("IK_Hand.R", 22, loc=ik_loc(left=1.20, fwd=-0.25, up=-0.65))

    # Dash lean forward (f27..33)
    for f in (27, 33):
        rig.key("spine", f, rot=(0, 0, 0), loc=(0.0, -0.50, -0.10))
        rig.key("spine.001", f, rot=(34, 0, 0))
        rig.key("spine.003", f, rot=(28, 0, 0), scale=(0.92, 1.12, 0.92))
        rig.key("spine.006", f, rot=(-42, 0, 0))
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.15, fwd=0.95, up=0.35))
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.15, fwd=-1.10, up=0.45))
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.95, fwd=-0.85, up=-0.55))
        rig.key("IK_Hand.R", f, loc=ik_loc(left=0.95, fwd=-0.85, up=-0.55))

    # --- BEAT 2 (37..84): Left Jab (f42, hitstop 42..44) -> Right Cross (f54, hitstop 54..56) -> Low Sweep (f70) ---
    # Brake into striking stance (f38)
    guard(38, crouch=0.42, lean=16)

    # LEFT JAB (f42..44 HITSTOP!)
    for f, interp in ((42, "CONSTANT"), (44, "BEZIER")):
        rig.key("spine", f, rot=(0, -28, 0), loc=(0.0, -0.42, -0.10), interp=interp)
        rig.key("spine.001", f, rot=(18, -16, 4), interp=interp)
        rig.key("spine.003", f, rot=(16, -24, 6), scale=(1.06, 0.95, 1.06), interp=interp)
        rig.key("spine.006", f, rot=(-20, 26, -4), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.20, fwd=0.80, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.20, fwd=-0.70, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.50, fwd=1.90, up=0.05), interp=interp)  # FULL JAB REACH!
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.10, fwd=0.45, up=-0.30), interp=interp)

    # Chamber Right Cross (f49)
    rig.key("spine", 49, rot=(0, -32, 0), loc=(0.0, -0.48, -0.12))
    rig.key("spine.001", 49, rot=(14, -22, 0))
    rig.key("spine.003", 49, rot=(14, -28, 0))
    rig.key("IK_Hand.L", 49, loc=ik_loc(left=-1.20, fwd=0.65, up=-0.35))
    rig.key("IK_Hand.R", 49, loc=ik_loc(left=0.75, fwd=-0.35, up=-0.25))

    # RIGHT CROSS (f54..56 HITSTOP!)
    for f, interp in ((54, "CONSTANT"), (56, "BEZIER")):
        rig.key("spine", f, rot=(0, 26, 0), loc=(0.0, -0.46, -0.11), interp=interp)
        rig.key("spine.001", f, rot=(22, 18, -6), interp=interp)
        rig.key("spine.003", f, rot=(20, 26, -8), scale=(1.08, 0.93, 1.08), interp=interp)
        rig.key("spine.006", f, rot=(-24, -28, 6), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.20, fwd=0.85, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.20, fwd=-0.65, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.95, fwd=-0.10, up=-0.45), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.55, fwd=1.95, up=0.10), interp=interp)  # FULL CROSS REACH!

    # LOW SWEEP KICK (f64 crouch -> f70 sweep R leg forward -> f78 recover)
    rig.key("spine", 64, rot=(0, -30, 0), loc=(0.0, -1.10, -0.25))
    rig.key("spine.001", 64, rot=(26, -18, 8))
    rig.key("spine.003", 64, rot=(22, -16, 8))
    rig.key("IK_Foot.L", 64, loc=ik_loc(left=0.25, fwd=0.25, up=0.0))
    rig.key("IK_Foot.R", 64, loc=ik_loc(left=-0.35, fwd=-0.65, up=0.20))
    rig.key("IK_Hand.L", 64, loc=ik_loc(left=-1.10, fwd=0.45, up=-1.35))  # brace low
    rig.key("IK_Hand.R", 64, loc=ik_loc(left=1.10, fwd=0.45, up=-0.85))

    rig.key("spine", 70, rot=(0, 42, -10), loc=(0.0, -1.15, -0.26))
    rig.key("spine.001", 70, rot=(18, 20, -12))
    rig.key("spine.003", 70, rot=(14, 24, -10))
    rig.key("spine.006", 70, rot=(-16, -24, 12))
    rig.key("IK_Foot.L", 70, loc=ik_loc(left=0.25, fwd=0.10, up=0.0))
    rig.key("IK_Foot.R", 70, loc=ik_loc(left=0.35, fwd=1.95, up=0.25))   # WIDE LOW SWEEP!
    rig.key("IK_Hand.L", 70, loc=ik_loc(left=-0.85, fwd=-0.40, up=-1.10))
    rig.key("IK_Hand.R", 70, loc=ik_loc(left=0.95, fwd=-0.30, up=-0.85))

    guard(82, crouch=0.45, lean=14)

    # --- BEAT 3 (85..144): Hit by Shoulder Bash (f95) -> Launched by Uppercut (f116..119 HITSTOP!) ---
    # Hit by shoulder bash (f95)
    rig.snap("spine", 95, rot=(0, 12, 0), loc=(0.0, -0.35, -0.08), frames=2)
    rig.snap("spine.001", 95, rot=(-20, 14, -8), frames=2)
    rig.snap("spine.003", 95, rot=(-24, 18, -10), scale=(0.92, 1.12, 0.92), frames=2)
    rig.snap("spine.006", 95, rot=(-32, -16, 14), frames=2)
    rig.key("IK_Foot.L", 95, loc=ik_loc(left=0.25, fwd=0.45, up=0.0))
    rig.key("IK_Foot.R", 95, loc=ik_loc(left=-0.25, fwd=-0.55, up=0.0))
    rig.snap("IK_Hand.L", 95, loc=ik_loc(left=-0.50, fwd=0.35, up=0.45), frames=2)
    rig.snap("IK_Hand.R", 95, loc=ik_loc(left=0.50, fwd=0.35, up=0.45), frames=2)

    # Staggered upright right before Uppercut (f108)
    guard(108, crouch=0.30, lean=-4)

    # HIT BY MASSIVE UPPERCUT! (f116..119 HITSTOP!)
    for f, interp in ((116, "CONSTANT"), (119, "BEZIER")):
        rig.key("spine", f, rot=(-28, 16, -10), loc=(0.0, 0.35, 0.0), interp=interp)
        rig.key("spine.001", f, rot=(-30, 12, -8), interp=interp)
        rig.key("spine.003", f, rot=(-28, 16, -12), scale=(0.88, 1.18, 0.88), interp=interp)
        rig.key("spine.006", f, rot=(-48, -12, 22), scale=(1.15, 1.15, 1.15), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=0.45, up=0.65), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=-0.25, up=0.45), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.35, fwd=-0.25, up=1.15), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=0.35, fwd=-0.25, up=1.25), interp=interp)

    # Launched high & tumbling backward in air (f132 -> f144)
    rig.key("spine", 132, rot=(-95, 10, -8), loc=(0.0, 0.0, 0.0))
    rig.key("spine.001", 132, rot=(-16, 0, 0))
    rig.key("spine.003", 132, rot=(-12, 0, 0), scale=(1, 1, 1))
    rig.key("spine.006", 132, rot=(-20, 0, 10), scale=(1, 1, 1))
    rig.key("IK_Foot.L", 132, loc=ik_loc(left=0.35, fwd=1.10, up=1.40))
    rig.key("IK_Foot.R", 132, loc=ik_loc(left=-0.35, fwd=0.80, up=1.10))
    rig.key("IK_Hand.L", 132, loc=ik_loc(left=-0.40, fwd=0.50, up=0.80))
    rig.key("IK_Hand.R", 132, loc=ik_loc(left=0.40, fwd=0.50, up=0.80))

    # --- BEAT 4 (145..196): Mid-Air Flip Recovery -> Spinning Kick CLASH (f178..182 HITSTOP!) ---
    # Tuck & flip upright (f154 -> f164)
    rig.key("spine", 154, rot=(25, 0, 0), loc=(0.0, 0.0, 0.0))
    rig.key("spine.001", 154, rot=(28, 0, 0))
    rig.key("spine.003", 154, rot=(24, 0, 0))
    rig.key("spine.006", 154, rot=(-30, 0, 0))
    rig.key("IK_Foot.L", 154, loc=ik_loc(left=0.25, fwd=0.90, up=1.25))
    rig.key("IK_Foot.R", 154, loc=ik_loc(left=-0.25, fwd=0.85, up=1.20))
    rig.key("IK_Hand.L", 154, loc=ik_loc(left=-1.10, fwd=0.80, up=-0.20))
    rig.key("IK_Hand.R", 154, loc=ik_loc(left=1.10, fwd=0.80, up=-0.20))

    # Coil for Diving Spinning Kick (f168)
    rig.key("spine", 168, rot=(18, -45, 10), loc=(0.0, 0.0, 0.0))
    rig.key("spine.001", 168, rot=(16, -24, 8))
    rig.key("spine.003", 168, rot=(14, -24, 6))
    rig.key("IK_Foot.L", 168, loc=ik_loc(left=0.20, fwd=0.20, up=0.90))
    rig.key("IK_Foot.R", 168, loc=ik_loc(left=-0.20, fwd=0.95, up=1.35))

    # FULL DIVING KICK CLASH! (f178..182 HITSTOP!)
    for f, interp in ((178, "CONSTANT"), (182, "BEZIER")):
        rig.key("spine", f, rot=(-16, 36, -16), loc=(0.0, 0.0, 0.0), interp=interp)
        rig.key("spine.001", f, rot=(12, 20, -10), interp=interp)
        rig.key("spine.003", f, rot=(10, 22, -8), scale=(1.12, 0.90, 1.12), interp=interp)
        rig.key("spine.006", f, rot=(-14, -36, 16), scale=(1.10, 1.10, 1.10), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=-0.65, up=0.95), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=0.10, fwd=2.05, up=1.55), interp=interp)  # FLYING KICK!
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.80, fwd=-0.65, up=0.25), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=0.95, fwd=0.45, up=-0.20), interp=interp)

    # --- BEAT 5 (197..240): Superhero Crouch Landing -> Final Hero Combat Stance ---
    # Touchdown crouch (f200)
    rig.key("spine", 200, rot=(0, -12, 0), loc=(0.0, -0.95, -0.22))
    rig.key("spine.001", 200, rot=(30, 8, 0))
    rig.key("spine.003", 200, rot=(26, 10, 0), scale=(1.10, 0.90, 1.10))
    rig.key("spine.006", 200, rot=(-42, -6, 0), scale=(1, 1, 1))
    rig.key("IK_Foot.L", 200, loc=ik_loc(left=0.35, fwd=0.80, up=0.0))
    rig.key("IK_Foot.R", 200, loc=ik_loc(left=-0.35, fwd=-0.65, up=0.0))
    rig.key("IK_Hand.L", 200, loc=ik_loc(left=-1.05, fwd=0.95, up=-1.35))
    rig.key("IK_Hand.R", 200, loc=ik_loc(left=0.85, fwd=-0.45, up=-0.45))

    # Rise to Hero Stance (f218 -> f240 breathing)
    guard(218, crouch=0.38, lean=14)
    guard(230, crouch=0.44, lean=16)
    guard(240, crouch=0.38, lean=14)
    return rig


def build_sleigh_rig_clip() -> Rig:
    """Build 240-frame IK + Torso combat animation for `sleigh` (metarig.004)."""
    rig = Rig("gibbson")
    rig.action("Sleigh_Combat_10s", fps=24, frames=240, style="gibbson")
    # Real clenched combat fists from frame 1 (core DSL hand_pose preset!)
    rig.hand_pose("BOTH", "fist", 1)

    def guard(f, crouch=0.35, lean=12.0, interp="BEZIER"):
        rig.key("spine", f, rot=(0, 18, 0), loc=(0.0, -crouch, -crouch * 0.2), interp=interp)
        rig.key("spine.001", f, rot=(lean, -10, 0), interp=interp)
        rig.key("spine.003", f, rot=(lean, -14, 0), scale=(1, 1, 1), interp=interp)
        rig.key("spine.006", f, rot=(-lean * 1.1, 6, 0), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=-0.55, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=0.65, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.15, fwd=0.85, up=-0.35), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.25, fwd=1.15, up=-0.20), interp=interp)

    # --- BEAT 1 (1..36): Steady Heavy Guard bracing for Elf's dash ---
    guard(1, crouch=0.35, lean=12)
    guard(24, crouch=0.48, lean=16)
    guard(36, crouch=0.52, lean=18)

    # --- BEAT 2 (37..84): Block Jab (f42..44) -> Block Cross (f54..56) -> Jump Dodge Sweep (f66..80) ---
    # BLOCK LEFT JAB (f42..44 HITSTOP!)
    for f, interp in ((42, "CONSTANT"), (44, "BEZIER")):
        rig.key("spine", f, rot=(0, 22, 0), loc=(0.0, -0.58, -0.14), interp=interp)
        rig.key("spine.001", f, rot=(8, -14, 6), interp=interp)
        rig.key("spine.003", f, rot=(6, -18, 8), scale=(1.08, 0.93, 1.08), interp=interp)
        rig.key("spine.006", f, rot=(-12, 16, -6), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=-0.65, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=0.75, up=0.0), interp=interp)
        # Both arms crossed high in front to block!
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.35, fwd=1.10, up=0.15), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.35, fwd=1.25, up=0.20), interp=interp)

    # BLOCK RIGHT CROSS (f54..56 HITSTOP!)
    for f, interp in ((54, "CONSTANT"), (56, "BEZIER")):
        rig.key("spine", f, rot=(0, -18, 0), loc=(0.0, -0.64, -0.15), interp=interp)
        rig.key("spine.001", f, rot=(6, 16, -8), interp=interp)
        rig.key("spine.003", f, rot=(4, 20, -10), scale=(1.10, 0.91, 1.10), interp=interp)
        rig.key("spine.006", f, rot=(-10, -18, 8), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=-0.70, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=0.75, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.35, fwd=1.25, up=0.22), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.35, fwd=1.05, up=0.15), interp=interp)

    # JUMP OVER ELF'S LOW SWEEP (f64 crouch -> f71 tucked mid-air -> f82 land)
    rig.key("spine", 64, rot=(0, 0, 0), loc=(0.0, -0.82, -0.20))
    rig.key("spine.001", 64, rot=(22, 0, 0))
    rig.key("spine.003", 64, rot=(18, 0, 0))
    rig.key("IK_Foot.L", 64, loc=ik_loc(left=0.25, fwd=0.10, up=0.0))
    rig.key("IK_Foot.R", 64, loc=ik_loc(left=-0.25, fwd=0.10, up=0.0))

    rig.key("spine", 71, rot=(0, 0, 0), loc=(0.0, 0.0, 0.0))
    rig.key("spine.001", 71, rot=(26, 0, 0))
    rig.key("spine.003", 71, rot=(22, 0, 0), scale=(0.94, 1.08, 0.94))
    rig.key("spine.006", 71, rot=(-28, 0, 0))
    rig.key("IK_Foot.L", 71, loc=ik_loc(left=0.25, fwd=0.70, up=1.35))   # knees tucked high!
    rig.key("IK_Foot.R", 71, loc=ik_loc(left=-0.25, fwd=0.65, up=1.30))
    rig.key("IK_Hand.L", 71, loc=ik_loc(left=-0.95, fwd=0.65, up=0.35))
    rig.key("IK_Hand.R", 71, loc=ik_loc(left=0.95, fwd=0.65, up=0.35))

    guard(82, crouch=0.55, lean=16)

    # --- BEAT 3 (85..144): Shoulder Bash (f95) -> Coil Low (f108) -> MASSIVE UPPERCUT (f116..119 HITSTOP!) ---
    # Shoulder bash ram (f95)
    rig.key("spine", 95, rot=(0, 38, 0), loc=(0.0, -0.52, -0.12))
    rig.key("spine.001", 95, rot=(28, 22, -10))
    rig.key("spine.003", 95, rot=(26, 26, -12), scale=(1.10, 0.91, 1.10))
    rig.key("spine.006", 95, rot=(-30, -34, 10))
    rig.key("IK_Foot.L", 95, loc=ik_loc(left=0.25, fwd=-0.85, up=0.0))
    rig.key("IK_Foot.R", 95, loc=ik_loc(left=-0.25, fwd=0.85, up=0.0))
    rig.key("IK_Hand.L", 95, loc=ik_loc(left=-1.10, fwd=0.35, up=-0.50))
    rig.key("IK_Hand.R", 95, loc=ik_loc(left=1.15, fwd=0.55, up=-0.40))

    # Deep Uppercut Coil (f108)
    rig.key("spine", 108, rot=(0, -34, 0), loc=(0.0, -0.95, -0.22))
    rig.key("spine.001", 108, rot=(30, -24, 10))
    rig.key("spine.003", 108, rot=(26, -28, 12), scale=(1.12, 0.88, 1.12))
    rig.key("spine.006", 108, rot=(-34, 30, -10))
    rig.key("IK_Foot.L", 108, loc=ik_loc(left=0.25, fwd=0.75, up=0.0))
    rig.key("IK_Foot.R", 108, loc=ik_loc(left=-0.25, fwd=-0.65, up=0.0))
    rig.key("IK_Hand.L", 108, loc=ik_loc(left=-1.20, fwd=0.85, up=-0.25))
    rig.key("IK_Hand.R", 108, loc=ik_loc(left=0.85, fwd=0.20, up=-1.35))  # fist coiled near knee!

    # EXPLOSIVE RIGHT UPPERCUT! (f116..119 HITSTOP!)
    for f, interp in ((116, "CONSTANT"), (119, "BEZIER")):
        rig.key("spine", f, rot=(0, 32, 0), loc=(0.0, -0.15, -0.04), interp=interp)
        rig.key("spine.001", f, rot=(-16, 22, -10), interp=interp)
        rig.key("spine.003", f, rot=(-18, 28, -12), scale=(0.90, 1.15, 0.90), interp=interp)
        rig.key("spine.006", f, rot=(-26, -26, 12), scale=(1.08, 1.08, 1.08), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=0.85, up=0.0), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=-0.70, up=0.0), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.85, fwd=-0.65, up=-0.65), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.45, fwd=1.55, up=1.45), interp=interp)  # SKYWARD UPPERCUT!

    # Follow-through & watch Elf fly up (f136)
    guard(136, crouch=0.35, lean=-6)
    rig.key("spine.006", 136, rot=(-36, 0, 0), scale=(1, 1, 1))

    # --- BEAT 4 (145..196): Leap Up & Counter-Punch CLASH (f178..182 HITSTOP!) ---
    # Crouch to leap (f158)
    rig.key("spine", 158, rot=(0, -18, 0), loc=(0.0, -0.88, -0.20))
    rig.key("spine.001", 158, rot=(28, -14, 0))
    rig.key("spine.003", 158, rot=(24, -18, 0))
    rig.key("IK_Foot.L", 158, loc=ik_loc(left=0.25, fwd=0.45, up=0.0))
    rig.key("IK_Foot.R", 158, loc=ik_loc(left=-0.25, fwd=-0.45, up=0.0))

    # MID-AIR COUNTER PUNCH CLASH! (f178..182 HITSTOP!)
    for f, interp in ((178, "CONSTANT"), (182, "BEZIER")):
        rig.key("spine", f, rot=(14, 34, 8), loc=(0.0, 0.0, 0.0), interp=interp)
        rig.key("spine.001", f, rot=(16, 20, -8), interp=interp)
        rig.key("spine.003", f, rot=(18, 26, -10), scale=(1.10, 0.90, 1.10), interp=interp)
        rig.key("spine.006", f, rot=(-28, -32, 10), scale=(1.10, 1.10, 1.10), interp=interp)
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.25, fwd=0.65, up=1.10), interp=interp)
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.25, fwd=-0.55, up=0.75), interp=interp)
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-0.95, fwd=-0.55, up=-0.35), interp=interp)
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.50, fwd=1.95, up=0.65), interp=interp)  # FULL CLASH PUNCH!

    # --- BEAT 5 (197..240): Knockback Floor Slide (IK feet braced at Z=0!) -> Final Hero Stance ---
    # Braced floor slide (f198..218) — feet LOCKED at up=0.0 while Object slides 4.5m!
    for f in (198, 214):
        rig.key("spine", f, rot=(0, 16, 0), loc=(0.0, -0.82, -0.20))
        rig.key("spine.001", f, rot=(-16, -10, 6))
        rig.key("spine.003", f, rot=(-14, -12, 8), scale=(1.06, 0.95, 1.06))
        rig.key("spine.006", f, rot=(18, 12, -8), scale=(1, 1, 1))
        rig.key("IK_Foot.L", f, loc=ik_loc(left=0.35, fwd=0.95, up=0.0))   # braced forward!
        rig.key("IK_Foot.R", f, loc=ik_loc(left=-0.35, fwd=-0.65, up=0.0))
        rig.key("IK_Hand.L", f, loc=ik_loc(left=-1.15, fwd=1.10, up=0.10))
        rig.key("IK_Hand.R", f, loc=ik_loc(left=1.15, fwd=0.95, up=-0.20))

    # Recover into Final Hero Guard (f224 -> f240)
    guard(224, crouch=0.38, lean=14)
    guard(233, crouch=0.44, lean=16)
    guard(240, crouch=0.38, lean=14)
    return rig


def animate_world_locomotion(elf, sleigh):
    """Animate world-space X/Z movement for both fighters, synchronized with Hitstop holds!"""
    # ELF world motion (maintains >= 2.8m torso separation during close combat!)
    elf_keys = [
        (1,   (-4.4, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (22,  (-4.4, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (34,  (-1.5, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),  # Dash arrival (3.1m from sleigh!)
        (42,  (-1.4, 0.0, ELF_GROUND_Z), 90.0, "CONSTANT"),  # Hitstop Jab
        (44,  (-1.4, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (54,  (-1.3, 0.0, ELF_GROUND_Z), 90.0, "CONSTANT"),  # Hitstop Cross
        (56,  (-1.3, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (70,  (-1.2, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),  # Low Sweep (sleigh jumps cleanly above!)
        (88,  (-1.5, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (95,  (-2.8, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),  # Knocked back cleanly by shoulder bash
        (110, (-2.6, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
        (116, (-2.5, 0.0, ELF_GROUND_Z + 0.3), 90.0, "CONSTANT"),  # Uppercut Hitstop!
        (119, (-2.5, 0.0, ELF_GROUND_Z + 0.3), 90.0, "BEZIER"),
        (134, (-3.6, 0.0, ELF_GROUND_Z + 3.2), 90.0, "BEZIER"),  # Launched high (framed cleanly!)
        (154, (-3.4, 0.0, ELF_GROUND_Z + 3.5), 90.0, "BEZIER"),  # Apex flip recovery
        (168, (-2.4, 0.0, ELF_GROUND_Z + 2.8), 90.0, "BEZIER"),  # Diving in!
        (178, (-1.4, 0.0, ELF_GROUND_Z + 2.0), 90.0, "CONSTANT"),  # MID-AIR CLASH HITSTOP!
        (182, (-1.4, 0.0, ELF_GROUND_Z + 2.0), 90.0, "BEZIER"),
        (194, (-3.2, 0.0, ELF_GROUND_Z + 0.9), 90.0, "BEZIER"),  # Rebound back
        (200, (-3.8, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),        # Crouch touchdown!
        (240, (-3.8, 0.0, ELF_GROUND_Z), 90.0, "BEZIER"),
    ]
    for f, loc, rz, mode in elf_keys:
        key_obj_xform(elf, f, loc=loc, rot_z_deg=rz, interp=mode)

    # SLEIGH world motion (maintains >= 2.8m torso separation!)
    sleigh_keys = [
        (1,   (4.4, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (22,  (4.4, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (34,  (1.6, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),  # Steps in to meet Elf!
        (42,  (1.6, 0.0, SLEIGH_GROUND_Z), -90.0, "CONSTANT"),  # Block Jab Hitstop
        (44,  (1.6, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (54,  (1.8, 0.0, SLEIGH_GROUND_Z), -90.0, "CONSTANT"),  # Block Cross Hitstop
        (56,  (1.8, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (64,  (1.8, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (71,  (1.8, 0.0, SLEIGH_GROUND_Z + 2.2), -90.0, "BEZIER"),  # Jump dodge over sweep!
        (82,  (1.6, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (95,  (0.4, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),  # Shoulder bash charge (3.2m from elf!)
        (108, (0.5, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (116, (0.4, 0.0, SLEIGH_GROUND_Z), -90.0, "CONSTANT"),  # Uppercut Hitstop!
        (119, (0.4, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
        (158, (0.9, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),  # Crouch to leap
        (178, (1.4, 0.0, SLEIGH_GROUND_Z + 2.2), -90.0, "CONSTANT"),  # MID-AIR CLASH HITSTOP!
        (182, (1.4, 0.0, SLEIGH_GROUND_Z + 2.2), -90.0, "BEZIER"),
        (198, (2.2, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),        # Touchdown start of slide
        (216, (6.0, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),        # 3.8m floor slide!
        (240, (6.0, 0.0, SLEIGH_GROUND_Z), -90.0, "BEZIER"),
    ]
    for f, loc, rz, mode in sleigh_keys:
        key_obj_xform(sleigh, f, loc=loc, rot_z_deg=rz, interp=mode)


def build_stage_and_fx(elf, sleigh):
    """Add dynamic multi-camera cuts, dramatic rim lighting, and stylized impact VFX."""
    # Anchor empty at combat center so cameras frame BOTH fighters cleanly
    anchor = bpy.data.objects.get("AF_Combat_Center")
    if anchor is None:
        anchor = bpy.data.objects.new("AF_Combat_Center", None)
        bpy.context.scene.collection.objects.link(anchor)
    anchor.location = (0.0, 0.0, 3.0)

    stage = Stage()
    stage.target("AF_Combat_Center")
    stage.lighting(
        preset="gibbson_rim",
        rim_color=(0.15, 0.72, 1.0),
        world_strength=0.45,
        key_energy=5500.0,
    )

    both = [elf.name, sleigh.name]

    # Cam 1 (f1..36): Wide Establishing -> Dolly in during Dash (auto-frames both!)
    stage.camera(
        "Cam_Wide_Dash",
        frame_start=1,
        lens=32.0,
        offset=(0.0, -18.5, 0.8),
        target=both,
        target_offset=(0.0, 0.0, 0.2),
        follow=True,
    ).dolly(20, 36, to_offset=(0.0, -14.5, 0.6))

    # Cam 2 (f37..84): Tight Side Action for Jab/Cross/Block + Impact Shakes
    cam2 = stage.camera(
        "Cam_Exchange",
        frame_start=37,
        lens=38.0,
        offset=(0.0, -13.5, 0.6),
        target=both,
        target_offset=(0.0, 0.0, 0.2),
        follow=True,
    )
    cam2.shake(42, 47, amp=0.18, freq=1, decay=True, seed=11)
    cam2.shake(54, 59, amp=0.22, freq=1, decay=True, seed=22)

    # Cam 3 (f85..144): Dramatic Low-Angle Hero Shot auto-tracking BOTH fighters as Elf launches!
    cam3 = stage.camera(
        "Cam_Uppercut_Low",
        frame_start=85,
        lens=26.0,
        offset=(-0.8, -14.5, -1.2),
        target=both,
        target_offset=(0.0, 0.0, 0.6),
        follow=True,
    )
    cam3.shake(95, 100, amp=0.16, freq=1, decay=True, seed=33)
    cam3.shake(116, 126, amp=0.35, freq=1, decay=True, seed=44)
    cam3.snap_zoom(116, 32.0, frames=2)

    # Cam 4 (f145..196): Mid-Air Clash Angle auto-tracking BOTH mid-air fighters!
    cam4 = stage.camera(
        "Cam_Air_Clash",
        frame_start=145,
        lens=30.0,
        offset=(0.0, -16.5, 0.8),
        target=both,
        target_offset=(0.0, 0.0, 0.4),
        follow=True,
    )
    cam4.shake(178, 190, amp=0.45, freq=1, decay=True, seed=55)
    cam4.snap_zoom(178, 38.0, frames=2)

    # Cam 5 (f197..240): Wide Finisher Slide + Hero Stance
    cam5 = stage.camera(
        "Cam_Finisher",
        frame_start=197,
        lens=28.0,
        offset=(0.0, -19.0, 0.8),
        target=both,
        target_offset=(0.0, 0.0, 0.0),
        follow=True,
    )
    cam5.shake(199, 206, amp=0.18, freq=1, decay=True, seed=66)
    cam5.dolly(216, 240, to_offset=(0.0, -16.5, 0.6))

    stage_adapter.apply_stage_to_scene(bpy.context, stage.spec, target_obj=anchor)

    # Scale light positions/sizes for 5.6m tall fighters so shadows & rim light pop!
    stage_col = bpy.data.collections.get("AnimForge_Stage")
    if stage_col:
        for obj in stage_col.objects:
            if obj.type == "LIGHT":
                obj.location.x *= 2.5
                obj.location.y *= 2.5
                obj.location.z = max(obj.location.z * 2.2, 4.5)
                if obj.data.type == "AREA":
                    obj.data.size *= 2.5
                obj.data.energy *= 2.5

    # --- Stylized VFX (`AnimForge_FX`) ---
    fx = FX()
    fx.target("AF_Combat_Center")

    # Beat 1: Elf Dash dust burst (right on floor Z=0.4)
    fx.puff(frame=24, offset=(-4.4, 0.0, 0.4), scale=1.6, duration=12)
    fx.puff(frame=28, offset=(-3.0, 0.0, 0.4), scale=1.2, duration=10)

    # Beat 2: Block sparks right at fist height (Z=3.6) + Low Sweep slash (Z=0.8)
    fx.hit_flash(frame=42, offset=(0.2, -0.3, 3.6), scale=1.3, duration=4, color=(1.0, 0.85, 0.25))
    fx.hit_flash(frame=54, offset=(0.3, -0.3, 3.7), scale=1.6, duration=5, color=(1.0, 0.55, 0.15))
    fx.slash(frame=69, offset=(0.1, -0.2, 0.8), rot=(0, 0, 15), scale=2.2, duration=6, color=(0.3, 0.9, 1.0))

    # Beat 3: Shoulder bash spark (Z=3.3) + MASSIVE UPPERCUT impact (Z=4.6)!
    fx.hit_flash(frame=95, offset=(-0.9, -0.3, 3.3), scale=1.5, duration=4, color=(1.0, 0.7, 0.2))
    fx.hit_flash(frame=116, offset=(-0.9, -0.3, 4.6), scale=2.4, duration=6, color=(1.0, 0.95, 0.4))
    fx.shockwave(frame=116, offset=(-0.9, -0.2, 4.6), rot=(90, 0, 0), scale=2.6, duration=10, color=(0.2, 0.85, 1.0))
    fx.slash(frame=115, offset=(-0.8, -0.2, 4.2), rot=(0, 75, 0), scale=2.5, duration=6, color=(1.0, 0.45, 0.15))

    # Beat 4: MID-AIR CLASH (f178) right at kick-vs-fist impact (Z=5.4)!
    fx.slash(frame=176, offset=(-0.2, -0.2, 5.2), rot=(25, -40, 0), scale=3.0, duration=7, color=(0.25, 1.0, 0.85))
    fx.hit_flash(frame=178, offset=(0.0, -0.4, 5.4), scale=3.2, duration=7, color=(1.0, 1.0, 0.6))
    fx.shockwave(frame=178, offset=(0.0, -0.3, 5.4), rot=(90, 0, 0), scale=4.2, duration=14, color=(1.0, 0.35, 0.15))

    # Beat 5: Touchdown & Floor Slide dust puffs (right on floor Z=0.4)
    fx.puff(frame=200, offset=(-3.8, 0.0, 0.4), scale=1.5, duration=12)
    fx.puff(frame=200, offset=(2.2, 0.0, 0.4), scale=1.4, duration=12)
    fx.puff(frame=206, offset=(3.8, 0.0, 0.4), scale=1.6, duration=12)
    fx.puff(frame=212, offset=(5.2, 0.0, 0.4), scale=1.5, duration=12)

    fx_adapter.apply_fx_to_scene(bpy.context, fx.spec, target_obj=anchor)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
    isolate_combat_collections()
    build_combat_arena()

    elf = bpy.data.objects["metarig.003"]
    sleigh = bpy.data.objects["metarig.004"]

    # Place cleanly at starting combat coordinates before IK setup
    elf.location = (-4.2, 0.0, ELF_GROUND_Z)
    elf.rotation_euler = (0.0, 0.0, math.radians(90.0))
    sleigh.location = (4.2, 0.0, SLEIGH_GROUND_Z)
    sleigh.rotation_euler = (0.0, 0.0, math.radians(-90.0))

    # Add 4-limb IK + Pole Targets to BOTH fighters
    elf_ik = ika.setup_humanoid_ik(bpy.context, elf)
    sleigh_ik = ika.setup_humanoid_ik(bpy.context, sleigh)
    print("IK_SETUP:", "elf=", elf_ik, "sleigh=", sleigh_ik)

    # Apply 10-second IK + Torso combat animations
    elf_rig = build_elf_rig_clip()
    sleigh_rig = build_sleigh_rig_clip()

    a1, m1 = ba.apply_clip_to_armature(bpy.context, elf, elf_rig.clip, reset_pose=True)
    a2, m2 = ba.apply_clip_to_armature(bpy.context, sleigh, sleigh_rig.clip, reset_pose=True)
    assert not m1, f"Elf missing bones: {m1}"
    assert not m2, f"Sleigh missing bones: {m2}"
    print(f"CLIPS_APPLIED: elf={len(a1)} bones, sleigh={len(a2)} bones")

    # Apply synchronized world-space locomotion + hitstop holds
    animate_world_locomotion(elf, sleigh)

    # Build multi-camera Stage + Rim Lighting + Stylized VFX
    build_stage_and_fx(elf, sleigh)

    # Configure scene playback & EEVEE viewport
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 240
    scene.frame_set(1)

    # Diagnostic check: verify floor grounding & clash contact!
    for f, label in ((1, "Guard"), (42, "Jab_Block"), (116, "Uppercut"), (178, "Air_Clash"), (206, "Floor_Slide")):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        efl = (elf.matrix_world @ elf.pose.bones["foot.L"].tail).z
        sfl = (sleigh.matrix_world @ sleigh.pose.bones["foot.L"].tail).z
        eh = elf.matrix_world @ elf.pose.bones["hand.L"].head
        sh = sleigh.matrix_world @ sleigh.pose.bones["hand.R"].head
        dist_hands = (eh - sh).length
        print(f"BEAT_CHECK f={f:3d} ({label:11s}): elf_footZ={efl:+.2f} sleigh_footZ={sfl:+.2f} hand_dist={dist_hands:.2f}m")

    # Relink palette texture if available locally so fighters render in true color (not magenta)
    local_palette = Path("/Users/tuandat/Documents/projects/tunnel-bait/assets/models/human_base_fair_toss_32_grid.png")
    if local_palette.exists():
        for img in bpy.data.images:
            if "fair_toss_32_grid" in img.name:
                img.filepath = str(local_palette)
                img.reload()

    # Automated Combat QA Validation across ALL 240 frames!
    qa = combat_validator.validate_combat_scene(
        scene,
        elf,
        sleigh,
        frame_start=1,
        frame_end=240,
        min_separation=2.3,
        floor_z=0.0,
        floor_tol=0.18,
        step=2,
    )
    print("COMBAT_QA:", qa)
    assert qa["passed"], f"Combat QA FAILED: {qa}"

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    print("SAVED_COMBAT_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
