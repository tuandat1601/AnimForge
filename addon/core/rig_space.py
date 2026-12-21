"""Character Spatial Frame, Rest Pose Calibration & Joint Axis Solver (Zero-bpy).

Provides a rig-agnostic, pure-Python spatial reference frame around any humanoid
armature so FK clips, IK targets/poles, and combat validators never rely on
hardcoded bone names, facing axes, or +/- rotation guesses.
"""

from dataclasses import dataclass, field
import math
import re
from typing import Dict, List, Optional, Tuple

Vec3 = Tuple[float, float, float]


# ---------------------------------------------------------------------------
# Pure-Python 3D Vector Math
# ---------------------------------------------------------------------------

def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a: Vec3) -> float:
    return math.sqrt(v_dot(a, a))


def v_norm(a: Vec3, fallback: Vec3 = (0.0, 0.0, 1.0)) -> Vec3:
    length = v_len(a)
    if length < 1e-6:
        return fallback
    return (a[0] / length, a[1] / length, a[2] / length)


def v_round(a: Vec3, digits: int = 4) -> List[float]:
    return [round(a[0], digits), round(a[1], digits), round(a[2], digits)]


def _parse_axis_override(axis_name: str) -> Optional[Vec3]:
    mapping = {
        "+X": (1.0, 0.0, 0.0),
        "-X": (-1.0, 0.0, 0.0),
        "+Y": (0.0, 1.0, 0.0),
        "-Y": (0.0, -1.0, 0.0),
        "+Z": (0.0, 0.0, 1.0),
        "-Z": (0.0, 0.0, -1.0),
    }
    return mapping.get(axis_name.strip().upper())


# ---------------------------------------------------------------------------
# Semantic Bone Auto-Detection (Rigify, Mixamo, VRM, Unity, Godot, Custom)
# ---------------------------------------------------------------------------

_IGNORE_PREFIXES = ("mch-", "org-", "vis-", "ik_", "pole_", "ctrl_", "root")

_CENTER_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "pelvis": (r"^spine$", r"^hips?$", r"^pelvis$", r"^c_root"),
    "chest": (r"^spine\.003$", r"^spine2$", r"^upper_?chest$", r"^chest$", r"^torso$"),
    "spine_mid": (r"^spine\.002$", r"^spine1$", r"^spine\.001$", r"^chest$"),
    "neck": (r"^spine\.004$", r"^neck(\.001)?$"),
    "head": (r"^spine\.006$", r"^head$"),
}

_LIMB_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "shoulder": (r"shoulder", r"clavicle", r"collar"),
    "upper_arm": (r"upper_?arm", r"^arm$", r"bicep", r"humerus"),
    "forearm": (r"fore_?arm", r"lower_?arm", r"elbow"),
    "hand": (r"^hand$", r"wrist"),
    "thigh": (r"thigh", r"upper_?leg", r"^up_?leg$"),
    "shin": (r"shin", r"calf", r"lower_?leg", r"^leg$"),
    "foot": (r"^foot$", r"ankle"),
}


def _strip_rig_prefix(name: str) -> str:
    """Strip common rig namespace prefixes (`mixamorig:`, `DEF-`, `J_Bip_`, etc.)."""
    s = name.strip()
    for prefix in ("mixamorig:", "mixamorig_", "DEF-", "ValveBiped.Bip01_", "Bip01_", "J_Bip_"):
        if s.lower().startswith(prefix.lower()):
            s = s[len(prefix):]
    return s


def _extract_side(clean_name: str) -> Tuple[Optional[str], str]:
    """Return ('L'|'R'|None, core_name_without_side)."""
    # Suffix patterns: .L, _L, -L, .l, _l, Left, Right
    m = re.match(r"^(.*?)[\._\-\s](l|left)$", clean_name, re.IGNORECASE)
    if m:
        return "L", m.group(1)
    m = re.match(r"^(.*?)[\._\-\s](r|right)$", clean_name, re.IGNORECASE)
    if m:
        return "R", m.group(1)

    # Prefix patterns: LeftArm, RightUpLeg, L_Arm, R_Hand, C_Hips
    m = re.match(r"^(left|l[\._\-])(.*)$", clean_name, re.IGNORECASE)
    if m and m.group(2):
        return "L", m.group(2)
    m = re.match(r"^(right|r[\._\-])(.*)$", clean_name, re.IGNORECASE)
    if m and m.group(2):
        return "R", m.group(2)

    return None, clean_name


def _is_helper_bone(name: str) -> bool:
    low = name.lower()
    return any(low.startswith(p) for p in _IGNORE_PREFIXES)


def detect_semantic_bones(
    bones: List[Dict[str, object]],
    overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Map standard humanoid roles to actual bone names in `bones`."""
    bone_names = [str(b["name"]) for b in bones]
    bone_set = set(bone_names)
    result: Dict[str, str] = {}

    def _score_priority(raw_name: str) -> int:
        # Prefer clean deform/metarig names over DEF- or numbered duplicates
        low = raw_name.lower()
        if low.startswith("def-"):
            return 1
        return 0

    candidates: Dict[str, List[Tuple[int, int, str]]] = {}

    for raw_name in bone_names:
        if _is_helper_bone(raw_name):
            continue
        clean = _strip_rig_prefix(raw_name)
        side, core = _extract_side(clean)
        core_norm = re.sub(r"([a-z])([A-Z])", r"\1_\2", core).lower()
        prio = _score_priority(raw_name)

        if side is None:
            for role, patterns in _CENTER_PATTERNS.items():
                for idx, pat in enumerate(patterns):
                    if re.search(pat, core_norm):
                        candidates.setdefault(role, []).append((idx, prio, raw_name))
                        break
        else:
            for base_role, patterns in _LIMB_PATTERNS.items():
                for idx, pat in enumerate(patterns):
                    if re.search(pat, core_norm):
                        role = f"{base_role}.{side}"
                        candidates.setdefault(role, []).append((idx, prio, raw_name))
                        break

    for role, matches in candidates.items():
        matches.sort(key=lambda item: (item[0], item[1], len(item[2])))
        result[role] = matches[0][2]

    # Fallback: if Rigify has no explicit `head` but has `spine.005`
    if "head" not in result and "spine.005" in bone_set:
        result["head"] = "spine.005"
    # Fallback: if no `chest` found, use `spine_mid` or `pelvis`
    if "chest" not in result:
        if "spine_mid" in result:
            result["chest"] = result["spine_mid"]
        elif "pelvis" in result:
            result["chest"] = result["pelvis"]

    if overrides:
        for role, bname in overrides.items():
            if bname in bone_set:
                result[role] = bname

    return result


# ---------------------------------------------------------------------------
# Named Spatial Anchors (Normalized Character Space: fwd, right, up)
#   fwd:   scaled by arm_length (0=centerline, +1=full reach forward)
#   right: scaled by shoulder_width (-0.5=left shoulder, +0.5=right shoulder)
#   up:    scaled by height (0=floor, 1=top of head)
# ---------------------------------------------------------------------------

DEFAULT_ANCHORS: Dict[str, Vec3] = {
    "FLOOR_CENTER": (0.0, 0.0, 0.0),
    "FLOOR_L": (0.0, -0.42, 0.0),
    "FLOOR_R": (0.0, 0.42, 0.0),
    "STEP_FWD_L": (0.45, -0.40, 0.0),
    "STEP_FWD_R": (0.45, 0.40, 0.0),
    "STEP_BACK_L": (-0.40, -0.40, 0.0),
    "STEP_BACK_R": (-0.40, 0.40, 0.0),
    "HIP_L": (0.05, -0.60, 0.50),
    "HIP_R": (0.05, 0.60, 0.50),
    "CHEST_FRONT": (0.45, 0.0, 0.74),
    "GUARD_FACE_L": (0.42, -0.32, 0.84),
    "GUARD_FACE_R": (0.42, 0.32, 0.84),
    "STRIKE_FWD": (0.95, 0.0, 0.78),
    "STRIKE_HIGH": (0.88, 0.0, 0.92),
    "STRIKE_LOW": (0.85, 0.0, 0.45),
    "OVERHEAD": (0.15, 0.0, 1.15),
    "REACH_L": (0.0, -1.60, 0.80),
    "REACH_R": (0.0, 1.60, 0.80),
}


@dataclass
class RestPoseInfo:
    """Detected rest pose classification and arm drop calibration."""

    pose_type: str = "T_POSE"  # T_POSE | A_POSE | RELAXED
    arm_drop_deg_l: float = 0.0
    arm_drop_deg_r: float = 0.0
    arm_drop_deg: float = 0.0

    def to_dict(self) -> Dict[str, object]:
        return {
            "pose_type": self.pose_type,
            "arm_drop_deg_l": round(self.arm_drop_deg_l, 2),
            "arm_drop_deg_r": round(self.arm_drop_deg_r, 2),
            "arm_drop_deg": round(self.arm_drop_deg, 2),
        }


@dataclass
class CharacterFrame:
    """Orthonormal character reference frame in Armature Local Space."""

    forward: Vec3 = (0.0, -1.0, 0.0)
    up: Vec3 = (0.0, 0.0, 1.0)
    left: Vec3 = (1.0, 0.0, 0.0)
    origin: Vec3 = (0.0, 0.0, 0.0)
    floor_z: float = 0.0
    height: float = 1.75
    hip_height: float = 0.92
    shoulder_height: float = 1.42
    shoulder_width: float = 0.38
    arm_length: float = 0.62
    leg_length: float = 0.84
    armature_scale: Vec3 = (1.0, 1.0, 1.0)

    @property
    def right(self) -> Vec3:
        return v_scale(self.left, -1.0)

    @property
    def world_height(self) -> float:
        return self.height * abs(self.armature_scale[2])

    def space_to_local(self, fwd: float, right: float, up: float) -> Vec3:
        """Convert normalized Character Space `(fwd, right, up)` to Armature Local position."""
        p = self.origin
        p = v_add(p, v_scale(self.forward, fwd * self.arm_length))
        p = v_add(p, v_scale(self.right, right * self.shoulder_width))
        p = v_add(p, v_scale(self.up, up * self.height))
        return p

    def anchor_local(self, anchor_name: str, offset: Vec3 = (0.0, 0.0, 0.0)) -> Vec3:
        """Resolve a named spatial anchor + normalized `(fwd, right, up)` offset to Local space."""
        key = anchor_name.strip().upper()
        if key not in DEFAULT_ANCHORS:
            raise ValueError(
                f"Unknown spatial anchor '{anchor_name}'. Valid: {', '.join(sorted(DEFAULT_ANCHORS))}"
            )
        base = DEFAULT_ANCHORS[key]
        return self.space_to_local(
            base[0] + offset[0],
            base[1] + offset[1],
            base[2] + offset[2],
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "forward": v_round(self.forward, 3),
            "up": v_round(self.up, 3),
            "left": v_round(self.left, 3),
            "origin": v_round(self.origin, 4),
            "floor_z": round(self.floor_z, 4),
            "height": round(self.height, 4),
            "hip_height": round(self.hip_height, 4),
            "shoulder_height": round(self.shoulder_height, 4),
            "shoulder_width": round(self.shoulder_width, 4),
            "arm_length": round(self.arm_length, 4),
            "leg_length": round(self.leg_length, 4),
            "armature_scale": v_round(self.armature_scale, 4),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CharacterFrame":
        return cls(
            forward=tuple(data.get("forward", (0.0, -1.0, 0.0))),
            up=tuple(data.get("up", (0.0, 0.0, 1.0))),
            left=tuple(data.get("left", (1.0, 0.0, 0.0))),
            origin=tuple(data.get("origin", (0.0, 0.0, 0.0))),
            floor_z=float(data.get("floor_z", 0.0)),
            height=float(data.get("height", 1.75)),
            hip_height=float(data.get("hip_height", 0.92)),
            shoulder_height=float(data.get("shoulder_height", 1.42)),
            shoulder_width=float(data.get("shoulder_width", 0.38)),
            arm_length=float(data.get("arm_length", 0.62)),
            leg_length=float(data.get("leg_length", 0.84)),
            armature_scale=tuple(data.get("armature_scale", (1.0, 1.0, 1.0))),
        )


@dataclass
class RigSpace:
    """Complete calibrated spatial model for a single Armature."""

    frame: CharacterFrame = field(default_factory=CharacterFrame)
    rest_pose: RestPoseInfo = field(default_factory=RestPoseInfo)
    semantic_bones: Dict[str, str] = field(default_factory=dict)
    joint_axes: Dict[str, Dict[str, Tuple[str, int]]] = field(default_factory=dict)
    bone_heads: Dict[str, Vec3] = field(default_factory=dict)
    bone_tails: Dict[str, Vec3] = field(default_factory=dict)

    def bone_for(self, role_or_name: str) -> str:
        """Resolve a semantic role (e.g. 'shin.L') or pass through an explicit bone name."""
        return self.semantic_bones.get(role_or_name, role_or_name)

    def resolve_rotation(
        self,
        role_or_bone: str,
        flex: float = 0.0,
        raise_fwd: float = 0.0,
        abduct: float = 0.0,
        twist: float = 0.0,
        clamp: bool = True,
        limit_scale: float = 1.0,
    ) -> Vec3:
        """Convert semantic joint angles (degrees) into local Euler XYZ `(rx, ry, rz)`.

        When `clamp=True` (default), enforces full-body anatomical joint limits
        (scaled by `limit_scale`, e.g. 1.0 for realistic/gibbson, 1.35 for cartoon/kotte).
        """
        if clamp:
            flex, raise_fwd, abduct, twist = self.clamp_semantic(
                role_or_bone,
                flex=flex,
                raise_fwd=raise_fwd,
                abduct=abduct,
                twist=twist,
                limit_scale=limit_scale,
            )

        bname = self.bone_for(role_or_bone)
        axis_map = self.joint_axes.get(bname)
        if not axis_map:
            return (flex + raise_fwd, twist, abduct)

        euler = [0.0, 0.0, 0.0]
        idx_of = {"X": 0, "Y": 1, "Z": 2}
        for action_name, deg in (
            ("flex", flex),
            ("raise_fwd", raise_fwd),
            ("abduct", abduct),
            ("twist", twist),
        ):
            if abs(deg) < 1e-6:
                continue
            spec = axis_map.get(action_name)
            if spec is None:
                continue
            axis_char, sign = spec
            euler[idx_of[axis_char]] += float(deg) * int(sign)
        return (euler[0], euler[1], euler[2])

    def limit_category_for(self, role_or_bone: str) -> Optional[str]:
        """Map any semantic role or bone name to its anatomical limit category."""
        return classify_anatomical_role(role_or_bone, self.semantic_bones)

    def clamp_semantic(
        self,
        role_or_bone: str,
        flex: float = 0.0,
        raise_fwd: float = 0.0,
        abduct: float = 0.0,
        twist: float = 0.0,
        limit_scale: float = 1.0,
    ) -> Tuple[float, float, float, float]:
        """Clamp semantic joint angles to anatomical range (never snaps backwards)."""
        cat = self.limit_category_for(role_or_bone)
        if cat is None:
            return flex, raise_fwd, abduct, twist
        limits = ANATOMICAL_LIMITS.get(cat)
        if not limits:
            return flex, raise_fwd, abduct, twist

        s = max(0.5, float(limit_scale))

        def _c(val: float, key: str) -> float:
            rng = limits.get(key)
            if rng is None:
                return val
            lo, hi = rng[0], rng[1]
            # Preserve strict zero-hinge floors (e.g. knee/elbow/finger cannot bend backwards)
            lo_eff = lo if lo >= 0.0 else lo * s
            hi_eff = hi if hi <= 0.0 else hi * s
            return max(lo_eff, min(hi_eff, float(val)))

        return (
            _c(flex, "flex"),
            _c(raise_fwd, "raise_fwd"),
            _c(abduct, "abduct"),
            _c(twist, "twist"),
        )

    def ik_offset_for_anchor(
        self,
        limb_role_or_ik_bone: str,
        anchor: str,
        offset: Vec3 = (0.0, 0.0, 0.0),
    ) -> Vec3:
        """Compute local `loc` offset for an `IK_*` bone (rest at wrist/ankle) to reach `anchor`."""
        target_pos = self.frame.anchor_local(anchor, offset=offset)
        return self.ik_offset_for_local_pos(limb_role_or_ik_bone, target_pos)

    def ik_offset_for_space(
        self,
        limb_role_or_ik_bone: str,
        fwd: float,
        right: float,
        up: float,
    ) -> Vec3:
        """Compute local `loc` offset for an `IK_*` bone to reach Character Space `(fwd, right, up)`."""
        target_pos = self.frame.space_to_local(fwd, right, up)
        return self.ik_offset_for_local_pos(limb_role_or_ik_bone, target_pos)

    def ik_offset_for_local_pos(self, limb_role_or_ik_bone: str, target_local_pos: Vec3) -> Vec3:
        """Compute `loc` offset from an IK bone's rest position to `target_local_pos`."""
        rest_pos = self._ik_rest_pos(limb_role_or_ik_bone)
        return v_sub(target_local_pos, rest_pos)

    def _ik_rest_pos(self, name: str) -> Vec3:
        if name in self.bone_heads:
            return self.bone_heads[name]
        # Map standard AnimForge IK bone names to their chain end bone tail
        ik_to_role = {
            "IK_Foot.L": "shin.L",
            "IK_Foot.R": "shin.R",
            "IK_Hand.L": "forearm.L",
            "IK_Hand.R": "forearm.R",
        }
        role = ik_to_role.get(name, name)
        bname = self.bone_for(role)
        if bname in self.bone_tails:
            return self.bone_tails[bname]
        return self.frame.origin

    def to_dict(self) -> Dict[str, object]:
        return {
            "character_frame": self.frame.to_dict(),
            "rest_pose": self.rest_pose.to_dict(),
            "semantic_bones": dict(self.semantic_bones),
            "joint_axes": {
                bname: {act: [ax, sgn] for act, (ax, sgn) in amap.items()}
                for bname, amap in self.joint_axes.items()
            },
            "joint_limits": ANATOMICAL_LIMITS,
        }


# ---------------------------------------------------------------------------
# Full-Body Anatomical Joint Limits (Degrees, Semantic Space)
# ---------------------------------------------------------------------------
# Every key is `(min_deg, max_deg)` for `(flex, raise_fwd, abduct, twist)`.
# Zero floors (`0.0`) prevent impossible hyper-extension (knees, elbows, fingers).
ANATOMICAL_LIMITS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "pelvis":     {"flex": (-35.0, 45.0),  "abduct": (-25.0, 25.0),  "twist": (-45.0, 45.0)},
    "spine":      {"flex": (-25.0, 40.0),  "abduct": (-25.0, 25.0),  "twist": (-35.0, 35.0)},
    "chest":      {"flex": (-30.0, 45.0),  "abduct": (-28.0, 28.0),  "twist": (-45.0, 45.0)},
    "neck":       {"flex": (-30.0, 40.0),  "abduct": (-30.0, 30.0),  "twist": (-45.0, 45.0)},
    "head":       {"flex": (-35.0, 45.0),  "abduct": (-35.0, 35.0),  "twist": (-65.0, 65.0)},
    "eye":        {"flex": (-25.0, 25.0),  "abduct": (-35.0, 35.0),  "twist": (-5.0, 5.0)},
    "mouth":      {"flex": (-5.0, 38.0),   "abduct": (-8.0, 8.0),    "twist": (-6.0, 6.0)},
    "shoulder":   {"flex": (-15.0, 25.0),  "raise_fwd": (-15.0, 20.0), "abduct": (-12.0, 28.0), "twist": (-15.0, 15.0)},
    "upper_arm":  {"raise_fwd": (-55.0, 175.0), "abduct": (-85.0, 175.0), "twist": (-75.0, 90.0)},
    "forearm":    {"flex": (0.0, 145.0),   "abduct": (-5.0, 5.0),    "twist": (-80.0, 85.0)},
    "hand":       {"flex": (-70.0, 75.0),  "abduct": (-25.0, 35.0),  "twist": (-30.0, 30.0)},
    "finger_01":  {"flex": (-12.0, 90.0),  "abduct": (-20.0, 20.0),  "twist": (-5.0, 5.0)},
    "finger_02":  {"flex": (0.0, 105.0),   "abduct": (0.0, 0.0),     "twist": (0.0, 0.0)},
    "finger_03":  {"flex": (0.0, 80.0),    "abduct": (0.0, 0.0),     "twist": (0.0, 0.0)},
    "thumb_01":   {"flex": (-20.0, 60.0),  "abduct": (-35.0, 55.0),  "twist": (-35.0, 35.0)},
    "thumb_02":   {"flex": (0.0, 75.0),    "abduct": (-10.0, 10.0),  "twist": (-10.0, 10.0)},
    "thumb_03":   {"flex": (0.0, 80.0),    "abduct": (0.0, 0.0),     "twist": (0.0, 0.0)},
    "thigh":      {"raise_fwd": (-45.0, 125.0), "abduct": (-25.0, 65.0), "twist": (-45.0, 45.0)},
    "shin":       {"flex": (0.0, 145.0),   "abduct": (0.0, 0.0),     "twist": (-8.0, 8.0)},
    "foot":       {"flex": (-55.0, 25.0),  "abduct": (-20.0, 20.0),  "twist": (-25.0, 25.0)},
    "toe":        {"flex": (-35.0, 45.0),  "abduct": (-8.0, 8.0),    "twist": (0.0, 0.0)},
}


def classify_anatomical_role(
    role_or_bone: str,
    semantic_bones: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """Identify which `ANATOMICAL_LIMITS` category applies to `role_or_bone`."""
    raw = role_or_bone.strip().lower()
    # Reverse-lookup semantic role if a literal bone name was passed
    if semantic_bones:
        for role, bname in semantic_bones.items():
            if bname.lower() == raw:
                raw = role.lower()
                break

    base = raw.replace(".l", "").replace(".r", "").replace("_l", "").replace("_r", "")
    if base in ANATOMICAL_LIMITS:
        return base
    if base in ("spine.004", "spine.005") or "neck" in base:
        return "neck"
    if base == "spine.006" or "head" in base:
        return "head"
    if base == "spine.003" or "chest" in base:
        return "chest"
    if base in ("spine.001", "spine.002"):
        return "spine"
    if any(k in base for k in ("eye", "mat", "con_nguoi", "pupil")):
        return "eye"
    if any(k in base for k in ("jaw", "mouth", "mieng", "lip", "chin")):
        return "mouth"
    if "thumb" in base:
        if "03" in base or "distal" in base:
            return "thumb_03"
        if "02" in base or "mid" in base:
            return "thumb_02"
        return "thumb_01"
    if any(k in base for k in ("f_index", "f_middle", "f_ring", "f_pinky", "finger", "index", "middle", "ring", "pinky")):
        if "03" in base or "distal" in base:
            return "finger_03"
        if "02" in base or "mid" in base:
            return "finger_02"
        return "finger_01"
    if "toe" in base:
        return "toe"
    if "foot" in base or "ankle" in base:
        return "foot"
    if "shin" in base or "calf" in base or "lower_leg" in base:
        return "shin"
    if "thigh" in base or "upper_leg" in base:
        return "thigh"
    if "forearm" in base or "lower_arm" in base:
        return "forearm"
    if "upper_arm" in base or "bicep" in base:
        return "upper_arm"
    if "shoulder" in base or "clavicle" in base:
        return "shoulder"
    if "hand" in base or "wrist" in base:
        return "hand"
    return None


# ---------------------------------------------------------------------------
# Calibration Pipeline (from rig_profile dict)
# ---------------------------------------------------------------------------

def _match_local_axis(bone_axes: Dict[str, List[float]], desired_axis: Vec3) -> Tuple[str, int]:
    """Find which local axis (X/Y/Z) and sign (+1/-1) best aligns with `desired_axis`."""
    best_axis = "X"
    best_sign = 1
    best_abs = -1.0
    for key in ("x", "y", "z"):
        vec = tuple(bone_axes.get(key, (0.0, 0.0, 0.0)))
        d = v_dot(vec, desired_axis)
        if abs(d) > best_abs:
            best_abs = abs(d)
            best_axis = key.upper()
            best_sign = 1 if d >= 0.0 else -1
    return best_axis, best_sign


def _solve_joint_axes(
    bones_by_name: Dict[str, Dict[str, object]],
    semantic_bones: Dict[str, str],
    frame: CharacterFrame,
) -> Dict[str, Dict[str, Tuple[str, int]]]:
    """Compute semantic FK axis/sign mappings for key humanoid joints."""
    joint_axes: Dict[str, Dict[str, Tuple[str, int]]] = {}

    for role, bname in semantic_bones.items():
        bdata = bones_by_name.get(bname)
        if not bdata or "axes" not in bdata:
            continue
        axes = bdata["axes"]
        bone_y = v_norm(tuple(axes.get("y", (0.0, 1.0, 0.0))), (0.0, 1.0, 0.0))

        is_left = role.endswith(".L")
        is_right = role.endswith(".R")
        outward = frame.left if is_left else (frame.right if is_right else frame.left)

        amap: Dict[str, Tuple[str, int]] = {"twist": ("Y", 1)}

        # Direction toward which `+flex` moves the bone's tail
        if role.startswith("shin"):
            flex_target = v_scale(frame.forward, -1.0)  # Knee bends backward
            raise_target = frame.forward
        elif role.startswith("thigh"):
            flex_target = frame.forward                 # Hip flexes leg forward
            raise_target = frame.forward
        elif role.startswith("foot"):
            flex_target = frame.up                      # Dorsiflexion (toes up)
            raise_target = frame.up
        elif role.startswith("forearm"):
            # Elbow flexes forward/inward toward chest
            flex_target = v_norm(v_add(frame.forward, v_scale(outward, -0.35)), frame.forward)
            raise_target = frame.forward
        elif role.startswith("upper_arm"):
            flex_target = frame.forward                 # Swing arm forward
            raise_target = frame.forward
        else:
            # Spine, chest, neck, head: flex bows forward
            flex_target = frame.forward
            raise_target = frame.forward

        flex_axis = v_norm(v_cross(bone_y, flex_target), frame.left)
        raise_axis = v_norm(v_cross(bone_y, raise_target), frame.left)
        # Abduction moves limb outward (or up for T-pose arms)
        abduct_target = frame.up if role.startswith(("upper_arm", "forearm")) and abs(v_dot(bone_y, outward)) > 0.6 else outward
        abduct_axis = v_norm(v_cross(bone_y, abduct_target), frame.forward)

        amap["flex"] = _match_local_axis(axes, flex_axis)
        amap["raise_fwd"] = _match_local_axis(axes, raise_axis)
        amap["abduct"] = _match_local_axis(axes, abduct_axis)
        joint_axes[bname] = amap

    return joint_axes


def calibrate_rig_space(
    profile: Dict[str, object],
    forward_override: Optional[str] = None,
    bone_overrides: Optional[Dict[str, str]] = None,
) -> RigSpace:
    """Build a complete `RigSpace` from a `rig_profile.json` dictionary."""
    bones: List[Dict[str, object]] = list(profile.get("bones", []))
    bones_by_name: Dict[str, Dict[str, object]] = {str(b["name"]): b for b in bones}
    semantic = detect_semantic_bones(bones, overrides=bone_overrides)

    bone_heads: Dict[str, Vec3] = {}
    bone_tails: Dict[str, Vec3] = {}
    for b in bones:
        name = str(b["name"])
        if "head" in b:
            bone_heads[name] = tuple(b["head"])
        if "tail" in b:
            bone_tails[name] = tuple(b["tail"])

    def _head(role: str) -> Optional[Vec3]:
        bname = semantic.get(role)
        return bone_heads.get(bname) if bname else None

    def _tail(role: str) -> Optional[Vec3]:
        bname = semantic.get(role)
        return bone_tails.get(bname) if bname else None

    def _length(role: str, default: float) -> float:
        bname = semantic.get(role)
        if bname and bname in bones_by_name:
            return float(bones_by_name[bname].get("length", default))
        return default

    # 1. Orthonormal Basis: up, left, forward
    pelvis_h = _head("pelvis")
    head_t = _tail("head") or _head("head")
    if pelvis_h and head_t:
        up_vec = v_norm(v_sub(head_t, pelvis_h), (0.0, 0.0, 1.0))
        # Snap to world Z if nearly vertical (within ~12 deg) for clean floor grounding
        if abs(up_vec[2]) > 0.97:
            up_vec = (0.0, 0.0, 1.0 if up_vec[2] >= 0.0 else -1.0)
    else:
        up_vec = (0.0, 0.0, 1.0)

    arm_l_h = _head("upper_arm.L") or _head("shoulder.L") or _head("thigh.L")
    arm_r_h = _head("upper_arm.R") or _head("shoulder.R") or _head("thigh.R")
    if arm_l_h and arm_r_h:
        raw_left = v_sub(arm_l_h, arm_r_h)
        # Orthogonalize against up_vec
        raw_left = v_sub(raw_left, v_scale(up_vec, v_dot(raw_left, up_vec)))
        left_vec = v_norm(raw_left, (1.0, 0.0, 0.0))
    else:
        left_vec = (1.0, 0.0, 0.0)

    fwd_vec = v_norm(v_cross(left_vec, up_vec), (0.0, -1.0, 0.0))

    # Apply explicit override if requested
    if forward_override:
        ov = _parse_axis_override(forward_override)
        if ov is not None:
            fwd_vec = ov
            left_vec = v_norm(v_cross(up_vec, fwd_vec), left_vec)

    # 2. Floor, origin, and anatomical dimensions
    all_pts = list(bone_heads.values()) + list(bone_tails.values())
    foot_pts = [p for p in (_head("foot.L"), _tail("foot.L"), _head("foot.R"), _tail("foot.R")) if p]
    if foot_pts:
        floor_z = min(v_dot(p, up_vec) for p in foot_pts)
        cx = sum(p[0] for p in foot_pts) / len(foot_pts)
        cy = sum(p[1] for p in foot_pts) / len(foot_pts)
    elif all_pts:
        floor_z = min(v_dot(p, up_vec) for p in all_pts)
        cx, cy = 0.0, 0.0
    else:
        floor_z, cx, cy = 0.0, 0.0, 0.0

    origin = (cx, cy, floor_z) if abs(up_vec[2]) > 0.99 else v_scale(up_vec, floor_z)

    if head_t:
        height = max(0.2, v_dot(head_t, up_vec) - floor_z)
    elif all_pts:
        height = max(0.2, max(v_dot(p, up_vec) for p in all_pts) - floor_z)
    else:
        height = 1.75

    hip_h = (v_dot(pelvis_h, up_vec) - floor_z) if pelvis_h else height * 0.52
    if arm_l_h and arm_r_h:
        sh_mid = v_scale(v_add(arm_l_h, arm_r_h), 0.5)
        shoulder_h = v_dot(sh_mid, up_vec) - floor_z
        shoulder_w = max(0.1, abs(v_dot(v_sub(arm_l_h, arm_r_h), left_vec)))
    else:
        shoulder_h = height * 0.81
        shoulder_w = height * 0.22

    def _segment_len(role_a: str, role_b: str, fallback_default: float) -> float:
        ha, hb = _head(role_a), _head(role_b)
        if ha and hb:
            d = v_len(v_sub(hb, ha))
            if d > 1e-4:
                return d
        return _length(role_a, fallback_default)

    arm_len = (
        _segment_len("upper_arm.L", "forearm.L", height * 0.17)
        + _segment_len("forearm.L", "hand.L", height * 0.16)
    )
    leg_len = (
        _segment_len("thigh.L", "shin.L", height * 0.25)
        + _segment_len("shin.L", "foot.L", height * 0.24)
    )
    scale_raw = profile.get("armature_scale", (1.0, 1.0, 1.0))
    arm_scale: Vec3 = (float(scale_raw[0]), float(scale_raw[1]), float(scale_raw[2]))

    frame = CharacterFrame(
        forward=fwd_vec,
        up=up_vec,
        left=left_vec,
        origin=origin,
        floor_z=floor_z,
        height=height,
        hip_height=hip_h,
        shoulder_height=shoulder_h,
        shoulder_width=shoulder_w,
        arm_length=arm_len,
        leg_length=leg_len,
        armature_scale=arm_scale,
    )

    # 3. Rest Pose Calibration (T-Pose vs A-Pose vs Relaxed)
    def _arm_drop(role: str, side_vec: Vec3) -> float:
        h, t = _head(role), _tail(role)
        if not (h and t):
            return 0.0
        d = v_norm(v_sub(t, h), side_vec)
        horiz = max(1e-6, v_dot(d, side_vec))
        vert_down = -v_dot(d, up_vec)
        return math.degrees(math.atan2(vert_down, horiz))

    drop_l = _arm_drop("upper_arm.L", left_vec)
    drop_r = _arm_drop("upper_arm.R", frame.right)
    avg_drop = 0.5 * (drop_l + drop_r)
    if avg_drop < 15.0:
        pose_type = "T_POSE"
    elif avg_drop <= 60.0:
        pose_type = "A_POSE"
    else:
        pose_type = "RELAXED"

    rest_pose = RestPoseInfo(
        pose_type=pose_type,
        arm_drop_deg_l=drop_l,
        arm_drop_deg_r=drop_r,
        arm_drop_deg=avg_drop,
    )

    # 4. Semantic Joint Axis Map
    joint_axes = _solve_joint_axes(bones_by_name, semantic, frame)

    return RigSpace(
        frame=frame,
        rest_pose=rest_pose,
        semantic_bones=semantic,
        joint_axes=joint_axes,
        bone_heads=bone_heads,
        bone_tails=bone_tails,
    )
