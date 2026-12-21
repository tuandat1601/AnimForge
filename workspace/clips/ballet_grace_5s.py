"""Ballet Grace (5.0s = 120 frames @ 24fps) — Hybrid FK Rotation + IK Grounding.

Architecture showcase (proportion-invariant across ANY body/limb length):
  - Grounded feet (`rig.ground`): automatically pinned in IK with flat sole lock (`AF_GROUND_ROT`).
  - Lifted leg (`F25..F101`) & BOTH arms (`F1..F120`): automatically switched to pure FK Rotation
    (`AF_IK = 0.0`) driven by `rig.bend()` + full-body `ANATOMICAL_LIMITS`.
    Result: straight graceful lines, natural rotational arcs, zero elbow chicken-wings, zero pole flip.
"""


def _arms_bras_bas(rig, frame: int, lag: int = 0) -> None:
    rig.bend("upper_arm.L", frame, abduct=-64.0, raise_fwd=18.0, twist=12.0)
    rig.bend("upper_arm.R", frame, abduct=-64.0, raise_fwd=18.0, twist=-12.0)
    rig.bend("forearm.L", frame + lag, flex=22.0, twist=8.0)
    rig.bend("forearm.R", frame + lag, flex=22.0, twist=-8.0)
    rig.bend("hand.L", frame + lag * 2, flex=-10.0, twist=10.0)
    rig.bend("hand.R", frame + lag * 2, flex=-10.0, twist=-10.0)


def build(rig):
    rig.action("Ballet_Grace_5s", fps=24, frames=120, start=1, style="neutral")

    chest = rig.space.bone_for("chest") if rig.space else "spine.003"
    head = rig.space.bone_for("head") if rig.space else "spine.006"

    # ------------------------------------------------------------------
    # EXPLICIT GROUND CONTACTS (Auto IK + Flat-Foot Lock on Z=0)
    # ------------------------------------------------------------------
    rig.ground("L", 1, 120, anchor="FLOOR_L")
    rig.ground("R", 1, 24, anchor="FLOOR_R")
    rig.ground("R", 102, 120, anchor="FLOOR_R")

    # Natural ballet finger cascade (`grace`)
    rig.hand_pose("BOTH", "grace", frame=1)

    # ------------------------------------------------------------------
    # F01: Bras Bas — poised standing start
    # ------------------------------------------------------------------
    rig.shift_weight(1, to="CENTER", crouch=0.02)
    rig.bend("spine.002", 1, flex=-2.0)
    rig.bend(chest, 1, flex=-4.0, twist=4.0)
    rig.bend(head, 1, flex=2.0, twist=-6.0, abduct=4.0)
    _arms_bras_bas(rig, 1, lag=0)

    # ------------------------------------------------------------------
    # F20: Demi-Plié & First Position (both feet flat on Z=0)
    # ------------------------------------------------------------------
    rig.shift_weight(20, to="CENTER", crouch=0.14)
    rig.bend("spine.002", 20, flex=2.0, twist=-6.0)
    rig.bend(chest, 20, flex=-4.0, twist=-10.0)
    rig.bend(head, 20, flex=4.0, twist=12.0, abduct=-6.0)

    rig.bend("upper_arm.L", 20, abduct=-26.0, raise_fwd=56.0, twist=18.0)
    rig.bend("upper_arm.R", 20, abduct=-26.0, raise_fwd=56.0, twist=-18.0)
    rig.bend("forearm.L", 23, flex=46.0, twist=14.0)
    rig.bend("forearm.R", 23, flex=46.0, twist=-14.0)
    rig.bend("hand.L", 25, flex=14.0, twist=14.0)
    rig.bend("hand.R", 25, flex=14.0, twist=-14.0)

    # Anchor FK leg rest at F24 right before right foot lifts off ground
    rig.bend("thigh.R", 24, raise_fwd=0.0, abduct=0.0, twist=0.0)
    rig.bend("shin.R", 24, flex=0.0)
    rig.bend("foot.R", 24, flex=0.0)

    # ------------------------------------------------------------------
    # F34: Port de Bras wide arc + shift weight onto planted left leg
    # ------------------------------------------------------------------
    rig.shift_weight(34, to="L", crouch=0.03)
    rig.bend("upper_arm.L", 34, abduct=18.0, raise_fwd=16.0, twist=-8.0)
    rig.bend("upper_arm.R", 34, abduct=18.0, raise_fwd=16.0, twist=8.0)
    rig.bend("forearm.L", 37, flex=16.0)
    rig.bend("forearm.R", 37, flex=16.0)
    rig.bend("hand.L", 39, flex=18.0)
    rig.bend("hand.R", 39, flex=18.0)

    # ------------------------------------------------------------------
    # F48: Passé & Fifth Position Crown (pure FK arms + FK lifted right leg)
    # ------------------------------------------------------------------
    rig.shift_weight(48, to="L", crouch=0.0)
    rig.bend("spine.002", 48, flex=-6.0, twist=8.0, abduct=-4.0)
    rig.bend(chest, 48, flex=-10.0, twist=12.0, abduct=-4.0)
    rig.bend(head, 48, flex=-5.0, twist=-14.0, abduct=8.0)

    # Lifted right leg in Passé (FK Rotation — zero pole flip)
    rig.bend("thigh.R", 48, raise_fwd=64.0, abduct=28.0, twist=24.0)
    rig.bend("shin.R", 48, flex=96.0)
    rig.bend("foot.R", 48, flex=-40.0)

    # Overhead ballet crown
    rig.bend("upper_arm.L", 48, abduct=66.0, raise_fwd=16.0, twist=-16.0)
    rig.bend("upper_arm.R", 48, abduct=66.0, raise_fwd=16.0, twist=16.0)
    rig.bend("forearm.L", 51, flex=44.0, twist=-12.0)
    rig.bend("forearm.R", 51, flex=44.0, twist=12.0)
    rig.bend("hand.L", 53, flex=-14.0, twist=14.0)
    rig.bend("hand.R", 53, flex=-14.0, twist=-14.0)

    # ------------------------------------------------------------------
    # F62: Diagonal Rond de Jambe (sweep right leg obliquely side-back)
    # ------------------------------------------------------------------
    rig.shift_weight(62, to="L", crouch=0.02)
    rig.bend("thigh.R", 62, raise_fwd=-10.0, abduct=40.0, twist=22.0)
    rig.bend("shin.R", 62, flex=20.0)
    rig.bend("foot.R", 62, flex=-46.0)

    rig.bend("upper_arm.L", 62, abduct=8.0, raise_fwd=74.0, twist=-6.0)
    rig.bend("upper_arm.R", 62, abduct=8.0, raise_fwd=-10.0, twist=8.0)
    rig.bend("forearm.L", 65, flex=12.0)
    rig.bend("forearm.R", 65, flex=14.0)
    rig.bend("hand.L", 67, flex=12.0)
    rig.bend("hand.R", 67, flex=14.0)

    # ------------------------------------------------------------------
    # F78: Diagonal Arabesque (long straight oblique leg + long graceful arms)
    # ------------------------------------------------------------------
    rig.shift_weight(78, to="L", crouch=0.02)
    rig.bend("spine.002", 78, flex=14.0, twist=-14.0, abduct=-6.0)
    rig.bend(chest, 78, flex=-12.0, twist=-16.0, abduct=-4.0)
    rig.bend(head, 78, flex=-10.0, twist=18.0, abduct=-6.0)

    # Straight oblique side-back extension + full pointe
    rig.bend("thigh.R", 78, raise_fwd=-42.0, abduct=48.0, twist=26.0)
    rig.bend("shin.R", 78, flex=4.0)
    rig.bend("foot.R", 78, flex=-52.0)

    # Long graceful straight arms (8-10 deg soft elbow — NEVER chicken-wing!)
    rig.bend("upper_arm.L", 78, abduct=10.0, raise_fwd=86.0, twist=-8.0)
    rig.bend("forearm.L", 81, flex=8.0, twist=-6.0)
    rig.bend("hand.L", 83, flex=-16.0, twist=6.0)

    rig.bend("upper_arm.R", 78, abduct=6.0, raise_fwd=-34.0, twist=12.0)
    rig.bend("forearm.R", 81, flex=10.0, twist=8.0)
    rig.bend("hand.R", 83, flex=-14.0, twist=-8.0)

    # ------------------------------------------------------------------
    # F94: Smooth leg descent back toward floor before landing at F102
    # ------------------------------------------------------------------
    rig.shift_weight(94, to="L", crouch=0.04)
    rig.bend("thigh.R", 94, raise_fwd=-8.0, abduct=12.0, twist=8.0)
    rig.bend("shin.R", 94, flex=10.0)
    rig.bend("foot.R", 94, flex=-14.0)

    # ------------------------------------------------------------------
    # F102: Soft Landing Demi-Plié (both feet pinned flat on Z=0)
    # ------------------------------------------------------------------
    rig.shift_weight(102, to="CENTER", crouch=0.12)
    rig.bend("spine.002", 102, flex=3.0, twist=4.0)
    rig.bend(chest, 102, flex=-2.0, twist=6.0)
    rig.bend(head, 102, flex=4.0, twist=-8.0, abduct=4.0)

    rig.bend("thigh.R", 102, raise_fwd=0.0, abduct=0.0, twist=0.0)
    rig.bend("shin.R", 102, flex=0.0)
    rig.bend("foot.R", 102, flex=0.0)

    rig.bend("upper_arm.L", 102, abduct=-28.0, raise_fwd=16.0, twist=8.0)
    rig.bend("upper_arm.R", 102, abduct=-28.0, raise_fwd=16.0, twist=-8.0)
    rig.bend("forearm.L", 105, flex=20.0)
    rig.bend("forearm.R", 105, flex=20.0)
    rig.bend("hand.L", 107, flex=-20.0, twist=8.0)
    rig.bend("hand.R", 107, flex=-20.0, twist=-8.0)
    rig.hand_pose("BOTH", "relaxed", frame=107)

    # ------------------------------------------------------------------
    # F120: Seamless return to F01 Bras Bas
    # ------------------------------------------------------------------
    rig.shift_weight(120, to="CENTER", crouch=0.02)
    rig.bend("spine.002", 120, flex=-2.0)
    rig.bend(chest, 120, flex=-4.0, twist=4.0)
    rig.bend(head, 120, flex=2.0, twist=-6.0, abduct=4.0)
    _arms_bras_bas(rig, 120, lag=0)
    rig.hand_pose("BOTH", "grace", frame=120)
