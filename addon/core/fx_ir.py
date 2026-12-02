"""Intermediate Representation (IR) for AnimForge Stylized VFX & Asset Spawner.

Pure Python data structures with zero Blender (bpy) dependencies.
Strictly decoupled from Animation (`ir.py`) and Stage (`stage_ir.py`).
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Vec3 = Tuple[float, float, float]
ColorRGB = Tuple[float, float, float]


@dataclass
class FxEvent:
    """Single VFX event timed to a frame and optionally anchored to a rig bone."""

    kind: str                       # "shockwave" | "hit_flash" | "slash" | "puff" | "spawn"
    name: str
    frame: int
    duration: int = 10
    at_bone: Optional[str] = None   # Pose bone name to sample world position at `frame`
    offset: Vec3 = (0.0, 0.0, 0.0)
    rot: Vec3 = (0.0, 0.0, 0.0)     # Euler degrees XYZ
    scale: float = 1.0
    color: ColorRGB = (1.0, 0.9, 0.4)
    emission: float = 10.0
    asset_path: Optional[str] = None
    asset_object: Optional[str] = None


@dataclass
class FxSpec:
    """Complete optional FX specification produced by `build_fx(fx)`."""

    name: str = "AnimForge_FX"
    target_name: Optional[str] = None
    events: List[FxEvent] = field(default_factory=list)
