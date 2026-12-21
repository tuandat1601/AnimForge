"""Intermediate Representation (IR) for AnimForge Stage (Camera & Lighting).

Pure Python data structures with zero Blender (bpy) dependencies.
Completely decoupled from Animation (`ir.py` / `dsl.py`) so game-asset users
who only need rig animation never have to use Stage.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Union

Vec3 = Tuple[float, float, float]
ColorRGB = Tuple[float, float, float]


@dataclass
class CameraShakeSpec:
    """Deterministic camera shake interval."""

    start: int
    end: int
    amp: float = 0.08       # World-space offset amplitude (meters)
    freq: int = 2           # Keyframe step in frames
    decay: bool = True      # Fade out amplitude toward `end`
    seed: int = 42


@dataclass
class SnapZoomSpec:
    """Fast focal-length punch-in or punch-out (Kotte/action style)."""

    frame: int
    to_lens: float
    frames: int = 3


@dataclass
class DollySpec:
    """Smooth camera movement from its current offset to `to_offset` over `start..end`."""

    start: int
    end: int
    to_offset: Vec3


@dataclass
class CameraShot:
    """Single camera setup and timeline cut point."""

    name: str
    frame_start: int = 1
    lens: float = 50.0
    offset: Vec3 = (0.0, -3.5, 1.4)
    target_offset: Vec3 = (0.0, 0.0, 1.2)
    dof_fstop: Optional[float] = None
    target: Optional[Union[str, List[str]]] = None  # Single object or multi-actor list for auto-framing
    bone: Optional[str] = None       # Optional bone subtarget on target Armature
    follow: bool = False             # If True, camera moves along with target object
    shakes: List[CameraShakeSpec] = field(default_factory=list)
    snap_zooms: List[SnapZoomSpec] = field(default_factory=list)
    dollies: List[DollySpec] = field(default_factory=list)


@dataclass
class LightRigSpec:
    """Lighting & World mood preset specification."""

    preset: str = "kotte_clean"     # "kotte_clean" | "gibbson_rim"
    rim_color: ColorRGB = (0.2, 0.6, 1.0)
    world_strength: Optional[float] = None
    key_energy: Optional[float] = None


@dataclass
class StageSpec:
    """Complete optional Stage specification produced by `build_stage(stage)`."""

    name: str = "AnimForge_Stage"
    target_name: Optional[str] = None
    lighting: Optional[LightRigSpec] = None
    cameras: List[CameraShot] = field(default_factory=list)
