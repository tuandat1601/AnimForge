"""Ballet Grace (5.0s = 120 frames @ 24fps) — Contact Grounding + Diagonal Arabesque.

Uses the Contact & Grounding Architecture:
  - `rig.ground("L", 1, 120)` pins the standing left foot flat on Z=0 for the entire clip.
  - `rig.ground("R", 1, 24)` & `rig.ground("R", 102, 120)` pin the right foot during stances.
  - `rig.shift_weight(...)` shifts pelvis COG over the planted foot without touching IK_Foot Z.
  - Right leg lifts on a diagonal turnout line (side-back oblique angle, straight leg,
    pointed toe `foot.R flex=-46`), never snapping straight back 90 deg along Y.
"""


def build(rig):
    rig.action("Ballet_Grace_5s", fps=24, frames=120, start=1, style="neutral")

    chest = rig.space.bone_for("chest") if rig.space else "spine.003"
    head = rig.space.bone_for("head") if rig.space else "spine.006"

    # ------------------------------------------------------------------
    # EXPLICIT GROUND CONTACTS (zero Z-lift, zero slide, flat sole lock)
    # ------------------------------------------------------------------
    rig.ground("L", 1, 120, anchor="FLOOR_L")
    rig.ground("R", 1, 24, anchor="FLOOR_R")
    rig.ground("R", 102, 120, anchor="FLOOR_R")

    # Natural ballet finger cascade (`grace`)
    rig.hand_pose("BOTH", "grace", frame=1)

    # ------------------------------------------------------------------
    # F01: Bras Bas — poised standing start
    # ------------------------------------------------------------------
    rig.shift_weight(1, to="CENTER", crouch=0.015)
    rig.bend("spine.002", 1, flex=-2.0)
    rig.bend(chest, 1, flex=-4.0, twist=4.0)
    rig.bend(head, 1, flex=2.0, twist=-6.0, abduct=4.0)

    rig.ik_pos("IK_Hand.L", 1, fwd=0.32, right=-0.48, up=0.46)
    rig.ik_pos("IK_Hand.R", 1, fwd=0.32, right=0.48, up=0.46)
    rig.bend("hand.L", 1, flex=-12.0, twist=12.0)
    rig.bend("hand.R", 1, flex=-12.0, twist=-12.0)

    # ------------------------------------------------------------------
    # F20: Demi-Plié & First Position (both feet stay strictly flat on Z=0)
    # ------------------------------------------------------------------
    rig.shift_weight(20, to="CENTER", crouch=0.075)
    rig.bend("spine.002", 20, flex=2.0, twist=-6.0)
    rig.bend(chest, 20, flex=-4.0, twist=-10.0)
    rig.bend(head, 20, flex=4.0, twist=12.0, abduct=-6.0)

    rig.ik_pos("IK_Hand.L", 20, fwd=0.52, right=-0.34, up=0.68)
    rig.ik_pos("IK_Hand.R", 20, fwd=0.52, right=0.34, up=0.68)
    rig.bend("hand.L", 23, flex=18.0, twist=18.0)
    rig.bend("hand.R", 23, flex=18.0, twist=-18.0)

    # ------------------------------------------------------------------
    # F34: Port de Bras mid-arc + shift weight onto planted left leg
    # ------------------------------------------------------------------
    rig.shift_weight(34, to="L", crouch=0.02)
    rig.ik_pos("IK_Hand.L", 34, fwd=0.36, right=-0.82, up=0.88)
    rig.ik_pos("IK_Hand.R", 34, fwd=0.36, right=0.82, up=0.88)
    rig.bend("hand.L", 37, flex=22.0, twist=10.0)
    rig.bend("hand.R", 37, flex=22.0, twist=-10.0)

    # ------------------------------------------------------------------
    # F48: Passé & Fifth Position Crown (weight centered over left foot)
    # ------------------------------------------------------------------
    rig.shift_weight(48, to="L", crouch=0.0)
    rig.bend("spine.002", 48, flex=-6.0, twist=8.0, abduct=-4.0)
    rig.bend(chest, 48, flex=-10.0, twist=12.0, abduct=-4.0)
    rig.bend(head, 48, flex=-5.0, twist=-14.0, abduct=8.0)

    rig.ik_pos("IK_Foot.R", 48, fwd=0.14, right=0.28, up=0.28)
    rig.bend("foot.R", 48, flex=-36.0)  # Pointed toe (plantarflexion)

    rig.ik_pos("IK_Hand.L", 48, fwd=0.14, right=-0.34, up=1.24)
    rig.ik_pos("IK_Hand.R", 48, fwd=0.14, right=0.34, up=1.24)
    rig.bend("hand.L", 51, flex=-16.0, twist=16.0)
    rig.bend("hand.R", 51, flex=-16.0, twist=-16.0)

    # ------------------------------------------------------------------
    # F62: Diagonal Rond de Jambe breakdown (sweep low & oblique side-back)
    # ------------------------------------------------------------------
    rig.shift_weight(62, to="L", crouch=0.01)
    rig.ik_pos("IK_Foot.R", 62, fwd=-0.16, right=0.62, up=0.18)
    rig.bend("foot.R", 62, flex=-42.0)

    rig.ik_pos("IK_Hand.L", 62, fwd=0.68, right=-0.30, up=0.96)
    rig.ik_pos("IK_Hand.R", 62, fwd=0.08, right=0.98, up=0.90)
    rig.bend("hand.L", 65, flex=14.0, twist=8.0)
    rig.bend("hand.R", 65, flex=16.0, twist=-10.0)

    # ------------------------------------------------------------------
    # F78: Diagonal Arabesque / Écarté Derrière (straight oblique leg + pointe)
    # ------------------------------------------------------------------
    rig.shift_weight(78, to="L", crouch=0.01)
    rig.bend("spine.002", 78, flex=14.0, twist=-14.0, abduct=-6.0)
    rig.bend(chest, 78, flex=-12.0, twist=-16.0, abduct=-4.0)
    rig.bend(head, 78, flex=-10.0, twist=18.0, abduct=-6.0)

    # Oblique side-back extension (acute angle from vertical, straight line, pointed toe)
    rig.ik_pos("IK_Foot.R", 78, fwd=-0.92, right=0.98, up=0.42)
    rig.bend("foot.R", 78, flex=-48.0)

    rig.ik_pos("IK_Hand.L", 78, fwd=0.92, right=-0.24, up=0.92)
    rig.ik_pos("IK_Hand.R", 78, fwd=-0.46, right=1.18, up=0.86)
    rig.bend("hand.L", 81, flex=-18.0, twist=6.0)
    rig.bend("hand.R", 81, flex=-14.0, twist=-8.0)

    # ------------------------------------------------------------------
    # F92: Smooth diagonal descent back toward FLOOR_R
    # ------------------------------------------------------------------
    rig.shift_weight(92, to="L", crouch=0.025)
    rig.ik_pos("IK_Foot.R", 92, fwd=-0.18, right=0.38, up=0.10)
    rig.bend("foot.R", 92, flex=-22.0)

    # ------------------------------------------------------------------
    # F102: Soft Landing Demi-Plié (both feet pinned flat on Z=0)
    # ------------------------------------------------------------------
    rig.shift_weight(102, to="CENTER", crouch=0.065)
    rig.bend("spine.002", 102, flex=3.0, twist=4.0)
    rig.bend(chest, 102, flex=-2.0, twist=6.0)
    rig.bend(head, 102, flex=4.0, twist=-8.0, abduct=4.0)

    rig.ik_pos("IK_Hand.L", 102, fwd=0.28, right=-0.76, up=0.60)
    rig.ik_pos("IK_Hand.R", 102, fwd=0.28, right=0.76, up=0.60)
    rig.bend("hand.L", 105, flex=-22.0, twist=10.0)
    rig.bend("hand.R", 105, flex=-22.0, twist=-10.0)
    rig.hand_pose("BOTH", "relaxed", frame=105)

    # ------------------------------------------------------------------
    # F120: Seamless return to F01 Bras Bas
    # ------------------------------------------------------------------
    rig.shift_weight(120, to="CENTER", crouch=0.015)
    rig.bend("spine.002", 120, flex=-2.0)
    rig.bend(chest, 120, flex=-4.0, twist=4.0)
    rig.bend(head, 120, flex=2.0, twist=-6.0, abduct=4.0)

    rig.ik_pos("IK_Hand.L", 120, fwd=0.32, right=-0.48, up=0.46)
    rig.ik_pos("IK_Hand.R", 120, fwd=0.32, right=0.48, up=0.46)
    rig.bend("hand.L", 120, flex=-12.0, twist=12.0)
    rig.bend("hand.R", 120, flex=-12.0, twist=-12.0)
    rig.hand_pose("BOTH", "grace", frame=120)
