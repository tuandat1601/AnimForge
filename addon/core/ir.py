"""Intermediate Representation (IR) for AnimForge clips.

Pure Python data structures with zero Blender (bpy) dependencies.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Vec3 = Tuple[float, float, float]


@dataclass
class Keyframe:
    """Single keyframe for a pose bone in local space (degrees for rotation)."""

    frame: int
    rot: Optional[Vec3] = None      # Euler XYZ in degrees
    loc: Optional[Vec3] = None      # Local offset (x, y, z)
    scale: Optional[Vec3] = None    # Local scale (x, y, z)
    interp: str = "BEZIER"          # BEZIER, LINEAR, CONSTANT


@dataclass
class BoneTrack:
    """Ordered keyframes belonging to a single bone."""

    bone: str
    keyframes: List[Keyframe] = field(default_factory=list)

    def add(self, kf: Keyframe) -> None:
        # Replace existing keyframe at the same frame if present
        for i, existing in enumerate(self.keyframes):
            if existing.frame == kf.frame:
                self.keyframes[i] = Keyframe(
                    frame=kf.frame,
                    rot=kf.rot if kf.rot is not None else existing.rot,
                    loc=kf.loc if kf.loc is not None else existing.loc,
                    scale=kf.scale if kf.scale is not None else existing.scale,
                    interp=kf.interp,
                )
                return
        self.keyframes.append(kf)
        self.keyframes.sort(key=lambda k: k.frame)


@dataclass
class AnimClip:
    """Complete animation clip produced by a DSL script."""

    name: str = "AnimForge_Clip"
    fps: int = 24
    start_frame: int = 1
    end_frame: int = 48
    tracks: Dict[str, BoneTrack] = field(default_factory=dict)

    def track(self, bone: str) -> BoneTrack:
        if bone not in self.tracks:
            self.tracks[bone] = BoneTrack(bone=bone)
        return self.tracks[bone]
