"""Ballet Grace (5.0s = 120 frames @ 24fps) — Spatial IK + Full-Body Limits + Wrist/Finger Craft.

Choreography:
  F01       : Bras Bas (grounded standing ready, soft low rounded arms, grace hands)
  F20       : Demi-Plié & First Position (soft knee bend, arms gather with wrist drag)
  F34       : Port de Bras mid-arc (arms sweep wide on the way up)
  F48       : Passé & Fifth Position Crown (right leg lifted to knee, arms overhead crown)
  F62       : Rond de Jambe breakdown (right foot sweeps low & wide around hip — zero pole flip)
  F78       : First Arabesque (right leg extended gracefully back, S-curve torso)
  F92       : Soft leg descent arc (glides down cleanly without running-knee hitch)
  F102      : Soft Landing Demi-Plié (absorb weight, arms float wide with wrist overlap)
  F120      : Return smoothly to Bras Bas (seamless 5s loop)
"""


def build(rig):
    rig.action("Ballet_Grace_5s", fps=24, frames=120, start=1, style="neutral")

    pelvis = rig.space.bone_for("pelvis") if rig.space else "spine"
    chest = rig.space.bone_for("chest") if rig.space else "spine.003"
    head = rig.space.bone_for("head") if rig.space else "spine.006"
    h = rig.space.frame.height if rig.space else 1.75

    # Natural ballet finger cascade (`grace`: soft index/pinky separation, relaxed thumb/middle)
    rig.hand_pose("BOTH", "grace", frame=1)

    # ------------------------------------------------------------------
    # F01: Bras Bas — poised standing start, soft low rounded arms
    # ------------------------------------------------------------------
    rig.key(pelvis, 1, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.015, 0.0))
    rig.bend("spine.002", 1, flex=-2.0)
    rig.bend(chest, 1, flex=-4.0, twist=4.0)
    rig.bend(head, 1, flex=2.0, twist=-6.0, abduct=4.0)

    rig.ik_to("IK_Foot.L", 1, "FLOOR_L", offset=(0.0, 0.0, h * 0.015))
    rig.ik_to("IK_Foot.R", 1, "FLOOR_R", offset=(0.0, 0.0, h * 0.015))
    rig.bend("foot.L", 1, flex=0.0)
    rig.bend("foot.R", 1, flex=0.0)

    rig.ik_pos("IK_Hand.L", 1, fwd=0.32, right=-0.48, up=0.46)
    rig.ik_pos("IK_Hand.R", 1, fwd=0.32, right=0.48, up=0.46)
    rig.bend("hand.L", 1, flex=-12.0, twist=12.0)
    rig.bend("hand.R", 1, flex=-12.0, twist=-12.0)

    # ------------------------------------------------------------------
    # F20: Demi-Plié & First Position (grounded feet, wrist drag while rising)
    # ------------------------------------------------------------------
    rig.key(pelvis, 20, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.055, 0.0))
    rig.bend("spine.002", 20, flex=2.0, twist=-6.0)
    rig.bend(chest, 20, flex=-4.0, twist=-10.0)
    rig.bend(head, 20, flex=4.0, twist=12.0, abduct=-6.0)

    rig.ik_to("IK_Foot.L", 20, "FLOOR_L", offset=(0.0, 0.0, h * 0.055))
    rig.ik_to("IK_Foot.R", 20, "FLOOR_R", offset=(0.0, 0.0, h * 0.055))

    rig.ik_pos("IK_Hand.L", 20, fwd=0.52, right=-0.34, up=0.68)
    rig.ik_pos("IK_Hand.R", 20, fwd=0.52, right=0.34, up=0.68)
    # +3f wrist drag as arms rise
    rig.bend("hand.L", 23, flex=18.0, twist=18.0)
    rig.bend("hand.R", 23, flex=18.0, twist=-18.0)

    # ------------------------------------------------------------------
    # F34: Port de Bras mid-arc (arms sweep wide & wrists trail softly)
    # ------------------------------------------------------------------
    rig.ik_pos("IK_Hand.L", 34, fwd=0.36, right=-0.82, up=0.88)
    rig.ik_pos("IK_Hand.R", 34, fwd=0.36, right=0.82, up=0.88)
    rig.bend("hand.L", 37, flex=22.0, twist=10.0)
    rig.bend("hand.R", 37, flex=22.0, twist=-10.0)

    # ------------------------------------------------------------------
    # F48: Passé & Fifth Position Crown (graceful upward lift)
    # ------------------------------------------------------------------
    rig.key(pelvis, 48, rot=(0.0, 0.0, 0.0), loc=(0.0, 0.0, 0.0))
    rig.bend("spine.002", 48, flex=-6.0, twist=8.0, abduct=-4.0)
    rig.bend(chest, 48, flex=-10.0, twist=12.0, abduct=-4.0)
    rig.bend(head, 48, flex=-5.0, twist=-14.0, abduct=8.0)

    rig.ik_to("IK_Foot.L", 48, "FLOOR_L")
    rig.ik_pos("IK_Foot.R", 48, fwd=0.14, right=0.22, up=0.30)
    rig.bend("foot.R", 48, flex=32.0)

    rig.ik_pos("IK_Hand.L", 48, fwd=0.14, right=-0.34, up=1.24)
    rig.ik_pos("IK_Hand.R", 48, fwd=0.14, right=0.34, up=1.24)
    rig.bend("hand.L", 51, flex=-16.0, twist=16.0)
    rig.bend("hand.R", 51, flex=-16.0, twist=-16.0)

    # ------------------------------------------------------------------
    # F62: Rond de Jambe breakdown (sweep foot low & wide — prevents knee flip)
    # ------------------------------------------------------------------
    rig.key(pelvis, 62, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.01, 0.0))
    rig.ik_to("IK_Foot.L", 62, "FLOOR_L", offset=(0.0, 0.0, h * 0.01))
    rig.ik_pos("IK_Foot.R", 62, fwd=-0.12, right=0.36, up=0.14)
    rig.bend("foot.R", 62, flex=34.0)

    rig.ik_pos("IK_Hand.L", 62, fwd=0.68, right=-0.30, up=0.96)
    rig.ik_pos("IK_Hand.R", 62, fwd=0.08, right=0.98, up=0.90)
    rig.bend("hand.L", 65, flex=14.0, twist=8.0)
    rig.bend("hand.R", 65, flex=16.0, twist=-10.0)

    # ------------------------------------------------------------------
    # F78: First Arabesque (fluid S-curve peak, long straight back leg)
    # ------------------------------------------------------------------
    rig.key(pelvis, 78, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.015, 0.0))
    rig.bend("spine.002", 78, flex=16.0, twist=-12.0)
    rig.bend(chest, 78, flex=-12.0, twist=-14.0)
    rig.bend(head, 78, flex=-10.0, twist=16.0, abduct=-5.0)

    rig.ik_to("IK_Foot.L", 78, "FLOOR_L", offset=(0.0, 0.0, h * 0.015))
    rig.ik_pos("IK_Foot.R", 78, fwd=-0.86, right=0.14, up=0.30)
    rig.bend("foot.R", 78, flex=38.0)

    rig.ik_pos("IK_Hand.L", 78, fwd=0.92, right=-0.20, up=0.88)
    rig.ik_pos("IK_Hand.R", 78, fwd=-0.62, right=1.18, up=0.82)
    rig.bend("hand.L", 81, flex=-18.0, twist=6.0)
    rig.bend("hand.R", 81, flex=-14.0, twist=-8.0)

    # ------------------------------------------------------------------
    # F92: Soft Leg Descent Arc (glides down gracefully toward floor)
    # ------------------------------------------------------------------
    rig.ik_to("IK_Foot.L", 92, "FLOOR_L", offset=(0.0, 0.0, h * 0.02))
    rig.ik_pos("IK_Foot.R", 92, fwd=-0.24, right=0.22, up=0.08)
    rig.bend("foot.R", 92, flex=20.0)

    # ------------------------------------------------------------------
    # F102: Soft Landing Demi-Plié (grounded feet, wrist float overlap)
    # ------------------------------------------------------------------
    rig.key(pelvis, 102, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.045, 0.0))
    rig.bend("spine.002", 102, flex=3.0, twist=4.0)
    rig.bend(chest, 102, flex=-2.0, twist=6.0)
    rig.bend(head, 102, flex=4.0, twist=-8.0, abduct=4.0)

    rig.ik_to("IK_Foot.L", 102, "FLOOR_L", offset=(0.0, 0.0, h * 0.045))
    rig.ik_to("IK_Foot.R", 102, "FLOOR_R", offset=(0.0, 0.0, h * 0.045))
    rig.bend("foot.R", 102, flex=0.0)

    rig.ik_pos("IK_Hand.L", 102, fwd=0.28, right=-0.76, up=0.60)
    rig.ik_pos("IK_Hand.R", 102, fwd=0.28, right=0.76, up=0.60)
    # Wrists float slightly up as arms descend (+3f overlap)
    rig.bend("hand.L", 105, flex=-22.0, twist=10.0)
    rig.bend("hand.R", 105, flex=-22.0, twist=-10.0)
    rig.hand_pose("BOTH", "relaxed", frame=105)

    # ------------------------------------------------------------------
    # F120: Seamless return to F01 Bras Bas
    # ------------------------------------------------------------------
    rig.key(pelvis, 120, rot=(0.0, 0.0, 0.0), loc=(0.0, -h * 0.015, 0.0))
    rig.bend("spine.002", 120, flex=-2.0)
    rig.bend(chest, 120, flex=-4.0, twist=4.0)
    rig.bend(head, 120, flex=2.0, twist=-6.0, abduct=4.0)

    rig.ik_to("IK_Foot.L", 120, "FLOOR_L", offset=(0.0, 0.0, h * 0.015))
    rig.ik_to("IK_Foot.R", 120, "FLOOR_R", offset=(0.0, 0.0, h * 0.015))
    rig.bend("foot.L", 120, flex=0.0)
    rig.bend("foot.R", 120, flex=0.0)

    rig.ik_pos("IK_Hand.L", 120, fwd=0.32, right=-0.48, up=0.46)
    rig.ik_pos("IK_Hand.R", 120, fwd=0.32, right=0.48, up=0.46)
    rig.bend("hand.L", 120, flex=-12.0, twist=12.0)
    rig.bend("hand.R", 120, flex=-12.0, twist=-12.0)
    rig.hand_pose("BOTH", "grace", frame=120)
