"""AnimForge v0.5 — Base Clip Architecture Template (Copy & Edit for New Clips).

Why `_template_clip.py` starts with `_`:
- `Batch Apply -> NLA` automatically ignores files starting with `_`.
- Both Human & AI can read this single file as the complete API & pattern cheatsheet
  without scanning the codebase from scratch.

================================================================================
QUICK CHEATSHEET (AnimForge v0.5 — Character Spatial Frame + FK/IK)
================================================================================
1. STYLES (`rig.action(..., style=...)`):
   - "neutral"      : Smooth Bezier baseline
   - "kotte"        : Snappy linear/constant holds, big overshoot, comedic punch
   - "kotte_horror" : Snappy horror jolts, erratic twitch, heavy slams
   - "gibbson"      : Fluid cinematic arcs, anticipation + overlap

2. HYBRID FK/IK & GROUNDING (Proportion-invariant across ANY limb length):
   - `rig.ground("L"|"R"|"BOTH", start_f, end_f, anchor="FLOOR_L")`
     Auto-enables IK + flat-foot lock (`AF_GROUND_ROT`) on Z=0 across `[start_f, end_f]`,
     and auto-releases to pure FK rotation outside grounded spans (zero pole flip!).
   - Arms automatically run in pure FK rotation (`AF_IK=0.0`) unless `IK_Hand.L/R` is keyed.
   - `rig.airborne(start_f, end_f)`  # Explicit jump/fly span where both feet may leave floor
   - `rig.shift_weight(frame, to="L"|"R"|"CENTER", crouch=0.10)`  # Scales by `leg_length`, never moves IK_Foot
   - `rig.ik_to(ik_bone, frame, anchor, offset=(fwd, right, up))`
   - IK Bones : "IK_Foot.L", "IK_Foot.R", "IK_Hand.L", "IK_Hand.R"
   - Feet     : "FLOOR_CENTER", "FLOOR_L", "FLOOR_R",
                "STEP_FWD_L", "STEP_FWD_R", "STEP_BACK_L", "STEP_BACK_R"
   - Torso    : "HIP_L", "HIP_R", "CHEST_FRONT"
   - Combat   : "GUARD_FACE_L", "GUARD_FACE_R",
                "STRIKE_FWD", "STRIKE_HIGH", "STRIKE_LOW", "OVERHEAD"
   - T-Reach  : "REACH_L", "REACH_R"
   - Custom   : `rig.ik_pos(ik_bone, frame, fwd=0.5, right=0.2, up=0.8)`
                (fwd: arm_length units | right: shoulder_width | up: height 0..1)

3. SEMANTIC FK + FULL-BODY JOINT LIMITS (Rig-agnostic, auto-clamped):
   - `rig.bend(role_or_bone, frame, flex=0, raise_fwd=0, abduct=0, twist=0, clamp=True)`
     Auto-clamps neck, head, eyes, mouth, spine, shoulders, wrists, ankles & fingers
     using `ANATOMICAL_LIMITS` (1.0x realistic, 1.35x kotte; never hyper-extends knees/elbows).
   - `rig.stance(frame, knee_deg=14)`          # Grounded FK crouch/idle
   - `rig.hand_pose("BOTH"|"L"|"R", "open"|"relaxed"|"grace"|"point"|"claw"|"fist", frame=1)`
     Uses natural index->pinky finger cascade gradient.
   - `rig.space.bone_for("pelvis"|"chest"|"head"|"upper_arm.L"|...)`

4. MOTION PRIMITIVES (Work on both FK and IK bones):
   - `rig.key(bone, frame, rot=..., loc=..., scale=..., interp=...)`
   - `rig.pose(bone, frame, rot=..., transition=8, antic=0.15, overshoot=0.1)`
   - `rig.snap(bone, frame, rot=..., frames=2)`
   - `rig.hold(bone, start, end)`              # Zero Bezier drift
   - `rig.shake(bone, start, end, deg=5, freq=2, axis="Z", decay=True)`
   - `rig.swing(bone, axis="X", deg=15, cycles=1.0, phase=0.0)`
   - `rig.overlap(bone, follow="spine.002", delay=3, scale=0.8)`

5. GOLDEN RULES:
   - Standing clips (idle/attack/block): keep `pelvis` `rot=(0, 0, 0)` so feet never swing.
   - Put all hunching, twisting, and sway on `chest` / `spine.001..003`.
   - For IK clips: click 'Setup IK' once in Blender N-Panel before 'Apply Clip' (sets
     hip/shoulder/knee/elbow anatomical IK limits). Never let IK interpolate straight
     through the hip/torso — add a mid-arc breakdown frame.
   - Wrist & Fingers: add +2..4f wrist drag/overlap and change `hand_pose` by phase.
   - Loop clips: match frame `end` pose to frame `1` pose cleanly.
   - Visual Self-Check: run `python3 cli.py preview --input <rig.blend> --clip <clip.py>`
     (check BOTH key poses AND mid-transition frames) before reporting done.
================================================================================
"""


def build(rig):
    # 1. Clip metadata & style
    rig.action("New_Clip_Name", fps=24, frames=48, start=1, style="gibbson")

    # 2. Resolve rig-agnostic core bones (works on Rigify, Mixamo, VRM, custom)
    pelvis = rig.space.bone_for("pelvis") if rig.space else "spine"
    chest = rig.space.bone_for("chest") if rig.space else "spine.003"
    head = rig.space.bone_for("head") if rig.space else "spine.006"
    hip_drop = -(rig.space.frame.height * 0.04) if rig.space else -0.07

    # 3. Hand silhouette preset
    rig.hand_pose("BOTH", "relaxed", frame=1)

    # 4. Base pose (Frame 1) — choose EITHER IK anchors OR FK `rig.stance(1)`
    rig.key(pelvis, 1, rot=(0.0, 0.0, 0.0), loc=(0.0, hip_drop, 0.0))
    rig.bend(chest, 1, flex=5.0)
    rig.bend(head, 1, flex=-4.0)

    if rig.space is not None:
        # --- IK MODE (requires 'Setup IK' on Armature) ---
        rig.ik_to("IK_Foot.L", 1, "FLOOR_L")
        rig.ik_to("IK_Foot.R", 1, "FLOOR_R")
        rig.ik_to("IK_Hand.L", 1, "GUARD_FACE_L")
        rig.ik_to("IK_Hand.R", 1, "GUARD_FACE_R")

        # 5. Anticipation (Frame 10)
        rig.bend(chest, 10, flex=8.0, twist=15.0)
        rig.ik_to("IK_Hand.R", 10, "HIP_R", offset=(-0.10, 0.05, 0.20))

        # 6. Action / Contact (Frame 18)
        rig.bend(chest, 18, flex=10.0, twist=-20.0)
        rig.ik_to("IK_Hand.R", 18, "STRIKE_FWD")
        rig.ik_to("IK_Foot.L", 18, "STEP_FWD_L")

        # 7. Recovery / Loop close (Frame 48 == Frame 1)
        rig.key(pelvis, 48, rot=(0.0, 0.0, 0.0), loc=(0.0, hip_drop, 0.0))
        rig.bend(chest, 48, flex=5.0)
        rig.bend(head, 48, flex=-4.0)
        rig.ik_to("IK_Foot.L", 48, "FLOOR_L")
        rig.ik_to("IK_Foot.R", 48, "FLOOR_R")
        rig.ik_to("IK_Hand.L", 48, "GUARD_FACE_L")
        rig.ik_to("IK_Hand.R", 48, "GUARD_FACE_R")
    else:
        # --- PURE FK FALLBACK (works without Setup IK) ---
        rig.stance(1, knee_deg=14.0)
        rig.stance(48, knee_deg=14.0)
