"""AnimForge Core - Pure Python animation, stage & FX IR/DSL (no bpy dependency)."""

from .dsl import Rig
from .fx_dsl import FX
from .fx_ir import FxEvent, FxSpec
from .ir import AnimClip, BoneTrack, Keyframe
from .rig_space import (
    DEFAULT_ANCHORS,
    CharacterFrame,
    RestPoseInfo,
    RigSpace,
    calibrate_rig_space,
    detect_semantic_bones,
)
from .shot_dsl import ActorBuilder, PropBuilder, Shot
from .shot_ir import (
    ActorTrackSpec,
    NlaLoopSpec,
    ObjectMoveSpec,
    PropAttachSpec,
    PropDetachSpec,
    PropTrackSpec,
    ShotSpec,
)
from .stage_dsl import CameraBuilder, Stage
from .stage_ir import (
    CameraShakeSpec,
    CameraShot,
    DollySpec,
    LightRigSpec,
    SnapZoomSpec,
    StageSpec,
)
from .styles import STYLES, StylePreset, get_style

__all__ = [
    "AnimClip",
    "BoneTrack",
    "Keyframe",
    "Rig",
    "CharacterFrame",
    "RestPoseInfo",
    "RigSpace",
    "DEFAULT_ANCHORS",
    "calibrate_rig_space",
    "detect_semantic_bones",
    "STYLES",
    "StylePreset",
    "get_style",
    "Stage",
    "StageSpec",
    "CameraBuilder",
    "CameraShot",
    "CameraShakeSpec",
    "SnapZoomSpec",
    "DollySpec",
    "LightRigSpec",
    "FX",
    "FxEvent",
    "FxSpec",
    "Shot",
    "ShotSpec",
    "ActorBuilder",
    "PropBuilder",
    "ActorTrackSpec",
    "PropTrackSpec",
    "NlaLoopSpec",
    "ObjectMoveSpec",
    "PropAttachSpec",
    "PropDetachSpec",
]
