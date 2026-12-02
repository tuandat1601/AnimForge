"""Intermediate Representation (IR) for AnimForge Film Mode (Shot / Director).

Pure Python data structures with zero Blender (bpy) dependencies.
Coordinates multi-actor layered animation (NLA loops + continuous acting +
object locomotion), prop interactions, dynamic Stage cameras/lighting, and FX
in a single unified Shot specification.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .fx_ir import FxSpec
from .ir import AnimClip
from .stage_ir import StageSpec

Vec3 = Tuple[float, float, float]


@dataclass
class NlaLoopSpec:
    """Repeating in-place clip placed onto an Actor's base NLA track (`AF_Base`)."""

    clip_name: str               # Filename stem in workspace/clips/ (e.g. "kotte_run")
    start: int
    end: int
    speed: float = 1.0           # Playback speed multiplier (>1 faster, <1 slower)
    blend_in: int = 0
    blend_out: int = 0


@dataclass
class ObjectMoveSpec:
    """World-space locomotion or rotation on an Armature or Prop Object."""

    start: int
    end: int
    to_loc: Optional[Vec3] = None
    from_loc: Optional[Vec3] = None
    to_rot_z: Optional[float] = None   # World Z rotation in degrees
    face_motion: bool = False          # Auto-rotate Z to face travel direction (-Y forward)
    interp: str = "BEZIER"             # BEZIER, LINEAR, CONSTANT


@dataclass
class PropAttachSpec:
    """Attach a Prop object to an Actor (optionally to a specific bone) at `frame`."""

    frame: int
    target_actor: str
    bone: Optional[str] = None


@dataclass
class PropDetachSpec:
    """Detach a Prop object from its parent actor at `frame`."""

    frame: int


@dataclass
class ActorTrackSpec:
    """All 3 animation layers for a single Armature actor inside a Shot."""

    name: str
    start_loc: Optional[Vec3] = None
    start_rot_z: Optional[float] = None
    loops: List[NlaLoopSpec] = field(default_factory=list)
    acting_clip: Optional[AnimClip] = None
    moves: List[ObjectMoveSpec] = field(default_factory=list)


@dataclass
class PropTrackSpec:
    """Locomotion and attach/detach timeline for a scene Prop object."""

    name: str
    start_loc: Optional[Vec3] = None
    attaches: List[PropAttachSpec] = field(default_factory=list)
    detaches: List[PropDetachSpec] = field(default_factory=list)
    moves: List[ObjectMoveSpec] = field(default_factory=list)


@dataclass
class ShotSpec:
    """Complete unified Film Shot specification produced by `build_shot(shot)`."""

    name: str = "AnimForge_Shot"
    fps: int = 24
    start_frame: int = 1
    end_frame: int = 120
    style: str = "neutral"
    actors: Dict[str, ActorTrackSpec] = field(default_factory=dict)
    props: Dict[str, PropTrackSpec] = field(default_factory=dict)
    stage: StageSpec = field(default_factory=StageSpec)
    fx: FxSpec = field(default_factory=FxSpec)
