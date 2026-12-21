"""Procedural animation DSL for AnimForge.

Designed to be short, readable, and low-token for AI and human editing.
Supports style presets (`neutral`, `kotte`, `gibbson`) and high-level motion
primitives (`pose`, `hold`, `snap`, `shake`, `swing`, `overlap`).
"""

import math
import random
from typing import Optional, Tuple

from .ir import AnimClip, ContactSpan, Keyframe, Vec3
from .rig_space import RigSpace
from .styles import StylePreset, get_style


def _vec_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vec_scale(v: Vec3, s: float) -> Vec3:
    return (v[0] * s, v[1] * s, v[2] * s)


class Rig:
    """Builder passed into clip scripts: `def build(rig): ...`"""

    def __init__(self, style: str = "neutral", space: Optional[RigSpace] = None) -> None:
        self.clip = AnimClip()
        self.style: StylePreset = get_style(style)
        self.space: Optional[RigSpace] = space

    def set_style(self, style: str) -> "Rig":
        """Switch active style preset mid-clip (`neutral`, `kotte`, `gibbson`)."""
        self.style = get_style(style)
        return self

    def action(
        self,
        name: str,
        fps: int = 24,
        frames: int = 48,
        start: int = 1,
        style: Optional[str] = None,
    ) -> "Rig":
        """Configure clip metadata (name, fps, frame range, optional style preset)."""
        self.clip.name = name
        self.clip.fps = int(fps)
        self.clip.start_frame = int(start)
        self.clip.end_frame = int(start + frames - 1)
        if style is not None:
            self.style = get_style(style)
        return self

    def _last_keyframe(self, bone: str, max_frame: int) -> Optional[Keyframe]:
        """Return the latest keyframe on `bone` at or before `max_frame`."""
        track = self.clip.tracks.get(bone)
        if track is None or not track.keyframes:
            return None
        latest = None
        for kf in track.keyframes:
            if kf.frame <= max_frame:
                latest = kf
            else:
                break
        return latest

    def key(
        self,
        bone: str,
        frame: int,
        rot: Optional[Vec3] = None,
        loc: Optional[Vec3] = None,
        scale: Optional[Vec3] = None,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Set a keyframe on a bone (rotation in degrees XYZ)."""
        mode = (interp or self.style.interp).upper()
        self.clip.track(bone).add(
            Keyframe(
                frame=int(frame),
                rot=rot,
                loc=loc,
                scale=scale,
                interp=mode,
            )
        )
        return self

    def hold(
        self,
        bone: str,
        start: int,
        end: int,
        rot: Optional[Vec3] = None,
        loc: Optional[Vec3] = None,
        scale: Optional[Vec3] = None,
    ) -> "Rig":
        """Hold a bone completely still from `start` to `end` (zero Bezier drift).

        If rot/loc/scale are omitted, copies the bone's pose at or before `start`.
        """
        start_f, end_f = int(start), int(end)
        if end_f < start_f:
            raise ValueError(f"hold(): end ({end_f}) must be >= start ({start_f})")

        prev = self._last_keyframe(bone, start_f)
        h_rot = rot if rot is not None else (prev.rot if prev else (0.0, 0.0, 0.0))
        h_loc = loc if loc is not None else (prev.loc if prev else None)
        h_scale = scale if scale is not None else (prev.scale if prev else None)

        # CONSTANT on start prevents Bezier drift during the hold;
        # style interp on end lets the next pose transition smoothly out.
        self.key(bone, start_f, rot=h_rot, loc=h_loc, scale=h_scale, interp="CONSTANT")
        if end_f > start_f:
            self.key(bone, end_f, rot=h_rot, loc=h_loc, scale=h_scale, interp=self.style.interp)
        return self

    def snap(
        self,
        bone: str,
        frame: int,
        rot: Optional[Vec3] = None,
        loc: Optional[Vec3] = None,
        scale: Optional[Vec3] = None,
        frames: Optional[int] = None,
    ) -> "Rig":
        """Fast snappy transition arriving at `frame` over `frames` (default: style.snap_frames).

        Locks the previous pose at `frame - n` so the bone doesn't drift early.
        """
        target_f = int(frame)
        n = max(1, int(frames if frames is not None else self.style.snap_frames))
        anchor_f = max(self.clip.start_frame, target_f - n)

        prev = self._last_keyframe(bone, anchor_f)
        if anchor_f < target_f:
            p_rot = prev.rot if (prev and prev.rot is not None) else ((0.0, 0.0, 0.0) if rot is not None else None)
            p_loc = prev.loc if (prev and prev.loc is not None) else ((0.0, 0.0, 0.0) if loc is not None else None)
            p_scale = prev.scale if (prev and prev.scale is not None) else ((1.0, 1.0, 1.0) if scale is not None else None)
            self.key(bone, anchor_f, rot=p_rot, loc=p_loc, scale=p_scale, interp="BEZIER")

        self.key(bone, target_f, rot=rot, loc=loc, scale=scale, interp=self.style.interp)
        return self

    def pose(
        self,
        bone: str,
        frame: int,
        rot: Optional[Vec3] = None,
        loc: Optional[Vec3] = None,
        scale: Optional[Vec3] = None,
        transition: Optional[int] = None,
        antic: Optional[float] = None,
        overshoot: Optional[float] = None,
    ) -> "Rig":
        """Style-aware pose arrival at `frame` with optional anticipation and overshoot."""
        target_f = int(frame)
        trans = max(1, int(transition if transition is not None else self.style.transition_frames))
        antic_amt = self.style.anticipation if antic is None else float(antic)
        over_amt = self.style.overshoot if overshoot is None else float(overshoot)

        start_f = max(self.clip.start_frame, target_f - trans)
        prev = self._last_keyframe(bone, start_f)

        prev_rot = prev.rot if (prev and prev.rot is not None) else (0.0, 0.0, 0.0)
        prev_loc = prev.loc if (prev and prev.loc is not None) else (0.0, 0.0, 0.0)
        prev_scale = prev.scale if (prev and prev.scale is not None) else (1.0, 1.0, 1.0)

        # Anchor start of transition
        if start_f < target_f:
            self.key(
                bone,
                start_f,
                rot=prev_rot if rot is not None else None,
                loc=prev_loc if loc is not None else None,
                scale=prev_scale if scale is not None else None,
                interp="BEZIER",
            )

        # Anticipation pull-back before moving toward target
        if antic_amt > 0.0 and trans >= 4:
            antic_f = start_f + max(1, trans // 3)
            if start_f < antic_f < target_f:
                a_rot = _vec_sub(prev_rot, _vec_scale(_vec_sub(rot, prev_rot), antic_amt)) if rot is not None else None
                a_loc = _vec_sub(prev_loc, _vec_scale(_vec_sub(loc, prev_loc), antic_amt)) if loc is not None else None
                self.key(bone, antic_f, rot=a_rot, loc=a_loc, interp="BEZIER")

        # Overshoot + settle, or direct landing
        if over_amt > 0.0:
            settle_f = min(self.clip.end_frame, target_f + max(2, trans // 3))
            o_rot = _vec_add(rot, _vec_scale(_vec_sub(rot, prev_rot), over_amt)) if rot is not None else None
            o_loc = _vec_add(loc, _vec_scale(_vec_sub(loc, prev_loc), over_amt)) if loc is not None else None
            o_scale = _vec_add(scale, _vec_scale(_vec_sub(scale, prev_scale), over_amt)) if scale is not None else None
            self.key(bone, target_f, rot=o_rot, loc=o_loc, scale=o_scale, interp="BEZIER")
            if settle_f > target_f:
                self.key(bone, settle_f, rot=rot, loc=loc, scale=scale, interp=self.style.interp)
        else:
            self.key(bone, target_f, rot=rot, loc=loc, scale=scale, interp=self.style.interp)

        return self

    def shake(
        self,
        bone: str,
        start: int,
        end: int,
        deg: float = 5.0,
        freq: int = 2,
        axis: str = "XYZ",
        seed: int = 42,
        loc_amp: float = 0.0,
        decay: bool = False,
    ) -> "Rig":
        """Deterministic jitter/shake on a bone between `start` and `end`.

        Great for Kotte panic shakes (`decay=False`) or impact recoil (`decay=True`).
        """
        start_f, end_f = int(start), int(end)
        step = max(1, int(freq))
        axes = axis.upper()
        rng = random.Random(seed)

        prev = self._last_keyframe(bone, start_f)
        base_rot = prev.rot if (prev and prev.rot is not None) else (0.0, 0.0, 0.0)
        base_loc = prev.loc if (prev and prev.loc is not None) else (0.0, 0.0, 0.0)

        span = max(1, end_f - start_f)
        f = start_f
        while f < end_f:
            factor = (1.0 - (f - start_f) / span) if decay else 1.0
            rx = base_rot[0] + (rng.uniform(-deg, deg) * factor if "X" in axes else 0.0)
            ry = base_rot[1] + (rng.uniform(-deg, deg) * factor if "Y" in axes else 0.0)
            rz = base_rot[2] + (rng.uniform(-deg, deg) * factor if "Z" in axes else 0.0)

            loc_val = None
            if loc_amp > 0.0:
                lx = base_loc[0] + (rng.uniform(-loc_amp, loc_amp) * factor if "X" in axes else 0.0)
                ly = base_loc[1] + (rng.uniform(-loc_amp, loc_amp) * factor if "Y" in axes else 0.0)
                lz = base_loc[2] + (rng.uniform(-loc_amp, loc_amp) * factor if "Z" in axes else 0.0)
                loc_val = (lx, ly, lz)

            self.key(bone, f, rot=(rx, ry, rz), loc=loc_val, interp="LINEAR")
            f += step

        # Return cleanly to base pose at end
        self.key(
            bone,
            end_f,
            rot=base_rot,
            loc=base_loc if loc_amp > 0.0 else None,
            interp=self.style.interp,
        )
        return self

    def overlap(
        self,
        bone: str,
        follow: str,
        delay: int = 3,
        scale: float = 1.0,
    ) -> "Rig":
        """Copy motion from `follow` bone onto `bone`, delayed by `delay` frames."""
        src_track = self.clip.tracks.get(follow)
        if src_track is None:
            return self

        d = int(delay)
        s = float(scale)
        for kf in src_track.keyframes:
            target_f = kf.frame + d
            if target_f > self.clip.end_frame:
                continue
            rot = _vec_scale(kf.rot, s) if kf.rot is not None else None
            loc = _vec_scale(kf.loc, s) if kf.loc is not None else None
            self.key(bone, target_f, rot=rot, loc=loc, interp=kf.interp)
        return self

    def swing(
        self,
        bone: str,
        axis: str = "X",
        deg: float = 15.0,
        start: Optional[int] = None,
        end: Optional[int] = None,
        cycles: float = 1.0,
        phase: float = 0.0,
        steps_per_cycle: int = 4,
        base_rot: Vec3 = (0.0, 0.0, 0.0),
    ) -> "Rig":
        """Generate a smooth sine-wave rotation swing on one axis (X, Y, or Z)."""
        start_f = self.clip.start_frame if start is None else int(start)
        end_f = self.clip.end_frame if end is None else int(end)
        axis_idx = {"X": 0, "Y": 1, "Z": 2}.get(axis.upper())
        if axis_idx is None:
            raise ValueError(f"Invalid axis '{axis}'. Expected 'X', 'Y', or 'Z'.")

        total_steps = max(2, int(round(cycles * steps_per_cycle)))
        span = end_f - start_f

        for i in range(total_steps + 1):
            t = i / total_steps
            frame = int(round(start_f + t * span))
            angle = math.sin(2.0 * math.pi * cycles * t + phase) * deg
            rot = list(base_rot)
            rot[axis_idx] += angle
            self.key(bone, frame, rot=(rot[0], rot[1], rot[2]))

        return self

    def bend(
        self,
        bone: str,
        frame: int,
        flex: float = 0.0,
        raise_fwd: float = 0.0,
        abduct: float = 0.0,
        twist: float = 0.0,
        interp: Optional[str] = None,
        clamp: bool = True,
    ) -> "Rig":
        """Semantic FK rotation using calibrated `RigSpace` joint axes (never flips +/- across rigs).

        Accepts either a semantic role (e.g. `'shin.L'`, `'forearm.R'`) or a literal bone name.
        Automatically clamps to full-body anatomical joint limits (`clamp=True` by default;
        cartoon styles like `kotte` get a 1.35x allowance while preserving zero-hinge floors).
        """
        if self.space is not None:
            target_bone = self.space.bone_for(bone)
            limit_scale = 1.35 if self.style.name.startswith("kotte") else 1.0
            rot = self.space.resolve_rotation(
                bone,
                flex=flex,
                raise_fwd=raise_fwd,
                abduct=abduct,
                twist=twist,
                clamp=clamp,
                limit_scale=limit_scale,
            )
        else:
            target_bone = bone
            rot = (flex + raise_fwd, twist, abduct)
        return self.key(target_bone, frame, rot=rot, interp=interp)

    def ik_to(
        self,
        ik_bone: str,
        frame: int,
        anchor: str,
        offset: Vec3 = (0.0, 0.0, 0.0),
        rot: Optional[Vec3] = None,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Move an IK target bone (`IK_Hand.L/R`, `IK_Foot.L/R`) to a named Character Space anchor.

        Requires `rig.space` (automatically injected by Blender Adapter when applying clips).
        """
        if self.space is None:
            raise RuntimeError(
                "rig.ik_to() requires a calibrated RigSpace (pass `space=` or run via AnimForge Blender Adapter)."
            )
        loc = self.space.ik_offset_for_anchor(ik_bone, anchor, offset=offset)
        return self.key(ik_bone, frame, rot=rot, loc=loc, interp=interp)

    def ik_pos(
        self,
        ik_bone: str,
        frame: int,
        fwd: float = 0.0,
        right: float = 0.0,
        up: float = 0.0,
        rot: Optional[Vec3] = None,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Move an IK target bone to normalized Character Space `(fwd, right, up)` coordinates."""
        if self.space is None:
            raise RuntimeError(
                "rig.ik_pos() requires a calibrated RigSpace (pass `space=` or run via AnimForge Blender Adapter)."
            )
        loc = self.space.ik_offset_for_space(ik_bone, fwd=fwd, right=right, up=up)
        return self.key(ik_bone, frame, rot=rot, loc=loc, interp=interp)

    def ground(
        self,
        foot: str,
        start_f: int,
        end_f: int,
        anchor: Optional[str] = None,
        offset_xy: Tuple[float, float] = (0.0, 0.0),
    ) -> "Rig":
        """Pin foot (`"L"`, `"R"`, or `"BOTH"`) flat to the floor `Z=0` across `[start_f, end_f]`.

        Guarantees zero Bezier drift and zero accidental Z lift during grounded intervals.
        Also records a `ContactSpan` so the Blender adapter locks flat-foot rotation and
        the validator verifies ground contact automatically.
        """
        if self.space is None:
            raise RuntimeError("rig.ground() requires a calibrated RigSpace.")
        f_key = foot.strip().upper()
        sides = ("L", "R") if f_key == "BOTH" else (f_key,)
        s_f = int(start_f)
        e_f = int(end_f)
        ox, oy = float(offset_xy[0]), float(offset_xy[1])

        for s in sides:
            ik_bone = f"IK_Foot.{s}"
            anc = anchor or f"FLOOR_{s}"
            # Keep ankle at its calibrated rest height so the foot sole stays strictly on Z=0
            # (FLOOR_L/R is at sole Z=0, whereas IK_Foot sits at the ankle joint above the sole).
            if anchor is None or anc in ("FLOOR_L", "FLOOR_R"):
                loc = (ox, oy, 0.0)
            else:
                raw_loc = self.space.ik_offset_for_anchor(ik_bone, anc, offset=(ox, oy, 0.0))
                # Zero out vertical component so grounded step anchors never sink the ankle below rest Z
                loc = (raw_loc[0], raw_loc[1], 0.0)
            if e_f > s_f:
                # CONSTANT holds the foot rock-solid across [s_f, e_f]; end key uses BEZIER for smooth lift after e_f
                self.key(ik_bone, s_f, loc=loc, interp="CONSTANT")
                self.key(ik_bone, e_f, loc=loc, interp="BEZIER")
            else:
                self.key(ik_bone, s_f, loc=loc, interp="BEZIER")
            self.clip.contacts.append(
                ContactSpan(
                    limb=s,
                    start_frame=s_f,
                    end_frame=e_f,
                    mode="GROUNDED",
                    anchor=anc,
                )
            )
        return self

    def airborne(self, start_f: int, end_f: int) -> "Rig":
        """Mark `[start_f, end_f]` as airborne (jump/fly/fall) so both feet may leave the floor."""
        self.clip.contacts.append(
            ContactSpan(
                limb="AIRBORNE",
                start_frame=int(start_f),
                end_frame=int(end_f),
                mode="AIRBORNE",
            )
        )
        return self

    def shift_weight(
        self,
        frame: int,
        to: str = "CENTER",
        crouch: float = 0.0,
        lean_fwd: float = 0.0,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Shift pelvis center-of-gravity over the supporting foot without ever moving `IK_Foot`.

        Args:
            to: `"L"`, `"R"`, or `"CENTER"` (lateral shift toward the planted foot).
            crouch: Fractional height drop `0.0..0.28` (e.g. `0.06` for soft demi-plié).
            lean_fwd: Optional slight forward pelvis shift in `arm_length` units.
        """
        pelvis = self.space.bone_for("pelvis") if self.space else "spine"
        leg_len = self.space.frame.leg_length if self.space else 0.80
        sw = self.space.frame.shoulder_width if self.space else 0.40
        # Scale crouch drop by real `leg_length` (immune to long-neck / tall-torso models)
        drop = -max(0.0, min(0.45, float(crouch))) * leg_len
        side_key = to.strip().upper()
        # In Rigify pelvis local space: +X is character's left, -X is character's right, +Y is up
        lat = 0.0
        if side_key == "L":
            lat = sw * 0.22
        elif side_key == "R":
            lat = -sw * 0.22
        fwd_shift = float(lean_fwd) * (self.space.frame.arm_length if self.space else 0.55)
        return self.key(
            pelvis,
            frame,
            rot=(0.0, 0.0, 0.0),
            loc=(lat, drop, fwd_shift),
            interp=interp,
        )

    def stance(
        self,
        frame: int,
        knee_deg: float = 14.0,
        leg_len: Optional[float] = None,
        spine_bone: str = "spine",
        thigh_l: str = "thigh.L",
        shin_l: str = "shin.L",
        foot_l: str = "foot.L",
        thigh_r: str = "thigh.R",
        shin_r: str = "shin.R",
        foot_r: str = "foot.R",
        spine_tilt_ratio: float = 0.25,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Place an FK humanoid rig in a grounded standing/crouching stance.

        If `rig.space` is calibrated, automatically resolves rig-agnostic bone names,
        leg length, and joint flexion signs; otherwise falls back to Rigify defaults.
        """
        a = abs(float(knee_deg))
        eff_leg_len = (
            float(leg_len)
            if leg_len is not None
            else (self.space.frame.leg_length if self.space is not None else 0.80)
        )
        drop = eff_leg_len * (1.0 - math.cos(math.radians(a)))
        # Account for slight rest tilt of Rigify pelvis bone (local Y vs Z)
        dy = -drop
        dz = -drop * float(spine_tilt_ratio)

        if self.space is not None:
            pelvis = self.space.bone_for("pelvis") if spine_bone == "spine" else spine_bone
            self.key(pelvis, frame, rot=(0.0, 0.0, 0.0), loc=(0.0, dy, dz), interp=interp)
            for side in ("L", "R"):
                self.bend(f"thigh.{side}", frame, flex=a, interp=interp)
                self.bend(f"shin.{side}", frame, flex=2.0 * a, interp=interp)
                self.bend(f"foot.{side}", frame, flex=a, interp=interp)
            return self

        self.key(spine_bone, frame, rot=(0.0, 0.0, 0.0), loc=(0.0, dy, dz), interp=interp)
        for th, sh, ft in ((thigh_l, shin_l, foot_l), (thigh_r, shin_r, foot_r)):
            self.key(th, frame, rot=(-a, 0.0, 0.0), interp=interp)
            self.key(sh, frame, rot=(2.0 * a, 0.0, 0.0), interp=interp)
            self.key(ft, frame, rot=(-a, 0.0, 0.0), interp=interp)
        return self

    def hand_pose(
        self,
        side: str,
        pose: str = "fist",
        frame: int = 1,
        interp: Optional[str] = None,
    ) -> "Rig":
        """Apply a natural Rigify finger pose with anatomical cascade gradient.

        Supported poses: `open`, `relaxed`, `grace`, `point`, `claw`, `fist`.
        `side` can be `"L"`, `"R"`, or `"BOTH"`.
        """
        key = pose.strip().lower()
        # (c1, c2, c3, t1, t2, cascade_multipliers_for_index_middle_ring_pinky)
        presets = {
            "open":    (4.0,  5.0,  4.0,   6.0,  6.0,  (0.70, 0.90, 1.10, 1.25)),
            "relaxed": (18.0, 22.0, 16.0, 12.0, 14.0,  (0.78, 0.94, 1.08, 1.22)),
            "grace":   (12.0, 18.0, 14.0, 18.0, 16.0,  (0.55, 1.35, 1.05, 0.75)),
            "point":   (78.0, 90.0, 72.0, 38.0, 42.0,  (0.05, 1.00, 1.05, 1.10)),
            "claw":    (35.0, 68.0, 52.0, 28.0, 32.0,  (0.85, 0.98, 1.06, 1.14)),
            "fist":    (78.0, 92.0, 74.0, 48.0, 52.0,  (0.95, 1.00, 1.02, 1.05)),
        }
        if key not in presets:
            raise ValueError(f"Unknown hand_pose '{pose}'. Valid: {', '.join(sorted(presets))}")

        c1, c2, c3, t1, t2, cascade = presets[key]
        s_up = side.strip().upper()
        sides = ("L", "R") if s_up == "BOTH" else (s_up,)
        fingers = ("f_index", "f_middle", "f_ring", "f_pinky")

        for s in sides:
            for fg, mult in zip(fingers, cascade):
                self.key(f"{fg}.01.{s}", frame, rot=(min(90.0, max(0.0, c1 * mult)), 0.0, 0.0), interp=interp)
                self.key(f"{fg}.02.{s}", frame, rot=(min(105.0, max(0.0, c2 * mult)), 0.0, 0.0), interp=interp)
                self.key(f"{fg}.03.{s}", frame, rot=(min(80.0, max(0.0, c3 * mult)), 0.0, 0.0), interp=interp)
            # Thumb curls inward into palm on Z (+Z for L, -Z for R) + bends down on +X
            z_sign = 1.0 if s == "L" else -1.0
            self.key(f"thumb.01.{s}", frame, rot=(min(60.0, t1 * 0.5), 0.0, min(55.0, t1) * z_sign), interp=interp)
            self.key(f"thumb.02.{s}", frame, rot=(min(75.0, max(0.0, t2)), 0.0, 0.0), interp=interp)
            self.key(f"thumb.03.{s}", frame, rot=(min(80.0, max(0.0, t2 * 0.8)), 0.0, 0.0), interp=interp)
        return self
